# 017 — `with migrate go`: Best-Effort Go-to-With Source Migrator

**Status.** Design & implementation proposal (Revision 3 — 2026-12-31, incorporates Codex's `xhigh` audit against the live CLI/compiler and `.reference/go/src/` at commit `1c3a1bac8b14c866d70b330e0229e5555670f577`). Built and landed **before** beginning [017-runtime-architecture.md](017-runtime-architecture.md) so the Go-to-With migrator is available as a working compiler tool for porting Go's runtime across all With targets (macOS, Linux, Windows, and WASI/wasm). Scope: **Tier 1 + Tier 2 only** (Tier 3 constructs emit loud `@migrate` markers).

> **Precedence over `pre-1.0-with-migrate-go-spec.md`:** This proposal supersedes the conflicting sections of [pre-1.0-with-migrate-go-spec.md](pre-1.0-with-migrate-go-spec.md) (`:36–50` package/`./...`/dry-run checking/unified-diff CLI, and `:323, 473, 505–519` rewrite tiers and concurrency examples) for this implementation: we deliver single-file migration, function extraction (`--fn`), Tier 1 (`--raw`), conservative Tier 2 (default), and marker-only Tier 3.

---

## 1. Purpose & Design Philosophy

[017-runtime-architecture.md](017-runtime-architecture.md) commits to porting Go's non-GC runtime core (`runtime/`, `sync/`, `internal/poll/`, `syscall/`, `os/`) into pure With as close to line-for-line as possible. Building **`with migrate go`** first gives us the tool to port one Go function at a time — and simultaneously lands Tier 1 + Tier 2 of [pre-1.0-with-migrate-go-spec.md](pre-1.0-with-migrate-go-spec.md) for ordinary Go code.

### Explicit Scope Boundary: "Best-Effort Draft (Tier 1 + Tier 2), Never 100% Compiling"

`with migrate go` is **deliberately a best-effort structural & semantic draft translator**, not a full Go type-checker or automatic GC-to-ownership solver:

- **Tier 1 (`--raw` mode — faithful syntax translation):** Parse real Go source using With's own compiler frontend architecture (`Lexer` → pool-backed `Ast` → recursive-descent/Pratt `Parser` → `Emit`), mechanically translate Go syntax into clean draft With while preserving exact identifiers, raw pointers, `uintptr`, and `goto`/labels, extract **one function at a time** (`--fn <name>`), and emit **loud `@migrate` markers** wherever syntax is unhandled or semantics require zero-GC review.
- **Tier 2 (default mode — conservative idiomatic semantic translations):** Layer the mechanical high-value Go→With transforms on top of Tier 1 via a lightweight **scoped binding & rewrite-eligibility pass** (NOT a full Go type checker): apply destructive rewrites (`(T, error)` → `Result[T, Error]` + `?`, `(T, bool)` → `Option[T]`, `[]T` → `List[T]`, `map[K]V` → `HashMap[K, V]`, channels/`select`, `sync.*`, stdlib mappings, `impl` receivers, `impl Error`, `pub`/visibility) **only when local declarations, return paths, and uses establish their meaning unambiguously** — otherwise preserve the original tuple/slice/expression and emit a specific `@migrate` marker (Laws 7 and 14).
- **Tier 3 (explicitly out of scope — loud flags only):** `interface{}`/`any`, `reflect`, implicit interface `impl` synthesis, CGo, `go:embed`, `recover()`, and automatic GC-to-ownership rewriting are **not** automated; they emit explicit `// @migrate(<kind>): ...` markers.
- **Iterative workflow:** Never expect emitted With to compile untouched. When porting a Go runtime function into `rt/` exposes a parser or emitter bug in `with migrate go`, **fix the migrator + add a regression fixture first**, re-run it, and then finish the zero-GC hand-port.

---

## 2. CLI Surface, Dispatch, & Modes

Wire cleanly into the existing `with migrate` entrypoint (`src/main.with:5632`, `src/Migrate.with`, `src/compiler/DriverOptions.with`) while leaving C migration (`with migrate <file.c|dir/>`) completely untouched.

> **Required dispatch fix (`src/main.with:1079–1086, 5632–5802`):** Today `src/main.with:1079–1086` excludes `migrate` from global unknown-option checking, `:5632–5641` enters C migration state immediately, `:5702–5704` skips `--diff`/`--stats`, `:5762–5764` picks the *last* positional arg as the source (which would misparse `with migrate go os.go --fn pidWait` as migrating `pidWait`!), and `build.with:5655–5660` wires migration tests only to C. **Dispatch Go *before* initializing any C migration state**, give Go its own strict option/argument parser (preserving C's existing parser untouched, including C directories named `go` unless followed by a `.go` target or explicit Go flags), and register a **dedicated self-hosted Go migration test lane** in `build.with` wired into `:gate` and the battery.

```text
with migrate go <file.go> [options]
with migrate <file.go> [options]          # auto-dispatched when source input ends in .go (never triggered by -o out.go)
```

| Flag | Purpose |
|---|---|
| `--fn <name>` | Emit only the named function or method (`semasleep`, `(*m).becomeSpinning`, `(*timer).lock`, `(*timers).lock`, `(*Process).pidWait`, or bare name when unambiguous). Parses the whole file so `const`/`iota` and `type` context remain available. **Ambiguity policy:** when a bare name matches multiple declarations (e.g., `(*timer).lock` vs `(*timers).lock` in `runtime/time.go:187,259`, or multiple `init()` in `runtime/proc.go:363,374`), fail loudly and list all receiver-qualified / line-numbered candidates (`init#1`, `init#2` or `init@<line>`). |
| `--with-deps` | Used with `--fn`: recursively emit file-local `const` (with `iota` context) and `type` declarations referenced by that function. |
| `--list` | List all top-level functions and methods in `<file.go>` (`receiver-qualified name`, line range, bodyless/foreign status) to drive function-by-function porting. |
| `--raw` | **Tier 1 systems/runtime mode.** Preserves exact Go identifiers (no `snake_case` renaming), keeps raw `*mut T`, `usize`/`uintptr` (with pre-rewrite portability markers), `goto`/labels, and suppresses Tier 2 app heuristics (`Result`/`?`, `fmt`, `List`, `HashMap`). Primary mode for porting `.reference/go/src/runtime/`. |
| `-o <path>` | Write emitted With to `<path>` (default: stdout when `--fn` or `--list` is given; `<stem>.with` for whole-file migration; refuses silently overwriting the `.go` input file). |
| `--stats` | Print counts of translated decls/stmts/exprs vs. `UnsupportedNode` fallbacks and `@migrate` markers (on stderr when draft output goes to stdout, keeping stdout cleanly pipeable). |
| `--diff` | Show original Go source alongside emitted With. |

The dedicated Go argument parser validates every flag strictly (missing values for `--fn`/`-o`, unknown options, invalid flag combinations such as `--list` + `--fn`, C directory named `go`, `.go` appearing as `-o` output, clean stdout/stderr separation). Because `with migrate go` is best-effort and not expected to compile untouched, it **never** invokes `migrate_apply_std_use_fixits` / `with check` on emitted output.

---

## 3. Architecture (Mirroring With's Own Compiler Frontend)

Build `with migrate go` in **100% pure With** under `src/compiler/` (zero comments in `src/` per `AGENTS.md`, `WITH_DEBUG_ALLOC=1` `leak count=0`, zero external dependencies), using the exact same flat pool-backed design as `src/Lexer.with`, `src/Ast.with`, and `src/Parser.with`:

```text
Go source (.go)
    │
    ▼
src/compiler/GoToken.with     GoTokenKind enum + GoTokenList (reuse Span, InternPool)
    │
    ▼
src/compiler/GoLexer.with     Go lexer + Go's exact automatic semicolon insertion (ASI,
    │                         including newlines inside /* ... */ comments & EOF)
    │                         Preserves file-leading, decl-attached, trailing, and EOF //go:* trivia
    ▼
src/compiler/GoAst.with       Flat pool-backed GoAstPool (GoNodeKind + GoNodeId indices,
    │                         preserving original Go types/aliases + GNK_UNSUPPORTED_* spans)
    ▼
src/compiler/GoParser.with    Recursive-descent decls/stmts + Pratt exprs (Go's exact 5
    │                         binary precedence levels + expression-depth header disambiguation
    │                         + delimiter-balanced forward-progress recovery)
    ▼
src/compiler/GoAnalyze.with   Lightweight pre-emission pass (runs in BOTH --raw and Tier 2):
    │                         1. Pre-rewrite portability analysis on original Go types/AST
    │                         2. Scoped binding & conservative Tier 2 rewrite eligibility
    │                         3. Recursive file-local dependency closure for --with-deps
    ▼
src/compiler/GoEmit.with      Tier 1 (--raw) + Tier 2 (default conservative idiomatic) emitter
    │                         (--fn, --with-deps, --list, --stats, --diff) + loud @migrate markers
    ▼
Draft With source (.with / stdout)
```

Also update `src/Migrate.with` (`enum MigrateLang` adds `Go`) so all non-C language migrators share one dispatch convention.

### 3.1 Flat Pool-Backed AST Ownership & Safe `UnsupportedNode` Recovery

1. **Testable explicit-destruction ownership (no recursive heap cycles):** Following `src/Ast.with:681–695`'s `AstPool` pattern keeps all AST nodes in flat `List` storage indexed by `i32` (`GoNodeId`) with bounded `Span` offsets (`src/Span.with:3–6`), making explicit teardown deterministic and verified under `WITH_DEBUG_ALLOC=1` (`leak count=0`) on every test run.
2. **Balanced, forward-progress recovery without leaking raw Go lines into draft code:** When `GoParser` hits an unsupported construct, it synchronizes to the next statement/declaration boundary while **balancing nested delimiters (`()`, `[]`, `{}`)** and **guaranteeing at least one token of forward progress** (never looping forever), constructs a `GNK_UNSUPPORTED_{DECL,STMT,EXPR}` node with exact byte `Span` offsets, and keeps parsing. `GoEmit` emits **every line** of the verbatim multiline Go slice with a leading `//` comment prefix (`// @migrate(unsupported): ...` followed by `//   <line>`) so a multiline fallback can never spill into executable draft With code — **Law 7: never silently drop a single line, and never emit corrupted draft code.**

---

## 4. Exact In-Scope Go Files & Functions Inventory (All Targets)

Every file and function below lives under `.reference/go/src/` pinned at Go commit **`1c3a1bac8b14c866d70b330e0229e5555670f577`** (32,460 total lines across **63 verified files**: **61 callable-bearing files + 2 data-only signal-table files**) and covers the non-GC runtime, sync, channel, poller, timer, process, and signal layers across **all With targets** (`darwin_aarch64`, `linux_x86_64`, `linux_aarch64`, `windows_x86_64`, `windows_aarch64`, and `wasm32`/`wasip1`). A machine-readable inventory manifest records every path, kind (`callable` vs `data-only`), and expected in-scope callables so tests distinguish self-contained committed fixtures (always run in clean worktrees where `.reference/` is absent) from the full 63-file local `.reference/go/` corpus verification. Functions belonging to Go's tracing GC, stop-the-world, stack copying, CPU profiler, race detector, `reflect`, `synctest`, or full `cgo` `extraM` handoff are explicitly **out of scope**.

### 4.1 Portable / Shared Runtime & Sync Core (16 files)

| File (`.reference/go/src/...`) | In-Scope Functions / Types / Data | Explicitly Out of Scope |
|---|---|---|
| `runtime/runtime2.go` | Core types & constants (`g`, `m`, `p`, `sudog`, `mutex`, `gobuf`, `schedt`, `waitReason`, `_G*`/`_P*` status constants; note: `note` is in `runtime/note_other.go:29`, `gQueue`/`gList` are in `runtime/proc.go:7803,7875`), `guintptr.{ptr,set,cas}`, `puintptr.{ptr,set}`, `muintptr.{ptr,set}`, `g.guintptr`, `waitReason.{String,isMutexWait,isSyncWait,isChanWait}` | `efaceOf`, `maybeTraceable*`, `setGNoWB`/`setMNoWB`, `isIdleInSynctest`, GC/write-barrier fields |
| `runtime/proc.go` *(core scheduler subset)* | `gopark`, `goparkunlock`, `park_m`, `parkunlock_c`, `goready`, `ready`, `acquireSudog`, `releaseSudog`, `schedule`, `execute`, `findRunnable`, `stealWork`, `dropg`, `goexit1`, `goexit0`, `gdestroy`, `gfput`, `gfget`, `gfpurge`, `stopm`, `startm`, `mPark`, `wakep`, `handoffp`, `mput`, `mget`, `acquirep`, `wirep`, `releasep`, `pidleput`, `pidleget`, `pidlegetSpinning`, `runqempty`, `runqput`, `runqputslow`, `runqputbatch`, `runqget`, `runqdrain`, `runqgrab`, `runqsteal`, `globrunqput`, `globrunqputhead`, `globrunqputbatch`, `globrunqget`, `globrunqgetbatch`, `injectglist`, `wakeNetPoller`, `resetspinning`, `(*m).becomeSpinning`, `pMask.{read,set,clear,any}`, `gQueue` + `gQueue.{empty,push,pushBack,pushBackAll,pop,popList}`, `gList` + `gList.{empty,push,pushAll,pop}`, `randomOrder.{reset,start}`, `randomEnum.{done,next,position}`, `gcd`, `entersyscall`, `entersyscallblock`, `exitsyscall`, `exitsyscallTryGetP`, `exitsyscallNoP`, `syscall_runtime_BeforeFork`, `syscall_runtime_AfterFork`, `syscall_runtime_AfterForkInChild` | `stopTheWorld*`, `startTheWorld*`, `gcstopm`, `forcegchelper`, `checkIdleGCNoP`, `cas*Gscan*`, `forEachP*`, `sigprof`, `setcpuprofilerate`, `needm`/`dropm`/`extraM`, `preempt*`, `updateMaxProcs*`, `schedtrace`, `doInit*` |
| `runtime/lock_sema.go` | `noteclear`, `notewakeup`, `notesleep`, `notetsleep_internal`, `notetsleep`, `notetsleepg` | `beforeIdle`, `checkTimeouts` |
| `runtime/lock_spinbit.go` | Free functions `key8`, `lockVerifyMSize`, `mutexWaitListHead`, `mutexPreferLowLatency`, `mutexContended`, `lock`, `lock2`, `unlock`, `unlock2`, `unlock2Wake` | `mutexSampleContention` |
| `runtime/sema.go` | `semTable.rootFor`, `readyWithTime`, `semacquire`, `semacquire1`, `semrelease`, `semrelease1` *(without implicit `goyield()` on unlock)*, `cansemacquire`, `semaRoot.{queue,dequeue,rotateLeft,rotateRight}`, `less`, `notifyListAdd`, `notifyListWait`, `notifyListNotifyAll`, `notifyListNotifyOne` | `synctestDurable` hooks, profiler sampling |
| `internal/sync/mutex.go` | `Mutex.{Lock,TryLock,lockSlow,Unlock,unlockSlow}` | — |
| `sync/rwmutex.go` | `RWMutex.{RLock,TryRLock,RUnlock,rUnlockSlow,Lock,TryLock,Unlock}` | `RLocker`, `rlocker.*`, `syscall_hasWaitingReaders` |
| `sync/cond.go` | `Cond.{Wait,Signal,Broadcast}` | `copyChecker`, `noCopy` |
| `sync/once.go` | `Once.{Do,doSlow}` *(adapted per §14.17 to reset on panic)* | — |
| `runtime/chan.go` | `makechan`, `chanbuf`, `full`, `empty`, `chansend1`, `chansend`, `send`, `sendDirect`, `closechan`, `chanrecv1`, `chanrecv2`, `chanrecv`, `recv`, `recvDirect`, `chanparkcommit`, `selectnbsend`, `selectnbrecv`, `chanlen`, `chancap`, `waitq.{enqueue,dequeue}` | `reflect_*`, `reflectlite_*`, `race*`, `timerchandrain` |
| `runtime/select.go` | `sellock`, `selunlock`, `selparkcommit`, `selectgo`, `hchan.sortkey`, `waitq.dequeueSudoG` | `reflect_rselect`, `selectsetpc`, `block` |
| `runtime/netpoll.go` | `pollInfo.{closing,eventErr,expiredReadDeadline,expiredWriteDeadline}`, `pollDesc.{info,publishInfo,setEventErr}`, `netpollGenericInit`, `netpollinited`, `poll_runtime_poll{Open,Close,Reset,Wait,WaitCanceled,SetDeadline,Unblock}`, `netpollready`, `netpollcheckerr`, `netpollblockcommit`, `netpollgoready`, `netpollblock`, `netpollunblock`, `netpolldeadlineimpl`, `netpoll{Deadline,ReadDeadline,WriteDeadline}`, `netpollAnyWaiters`, `netpollAdjustWaiters` | `pollCache.{alloc,free}` persistent 512B pointer-packing (replaced by generational `(slot, gen)` table), `makeArg` |
| `runtime/time.go` | `timer.{init,lock,unlock,updateHeap,stop,modify,needsAdd,maybeAdd,reset,unlockAndRun}`, `timerWhen.less`, `timers.{lock,unlock,addHeap,deleteMin,cleanHead,take,adjust,wakeTime,check,run,updateMinWhenHeap,updateMinWhenModified,siftUp,siftDown,initHeap}`, `timeSleep`, `resetForSleep`, `newTimer`, `stopTimer`, `resetTimer`, `goroutineReady`, `timeSleepUntil` | `synctestBubble`, `trace`/`trace1`, `crypto_internal_fips140deps_*`, `maybeRunChan`/`blockTimerChan`/`unblockTimerChan` |
| `internal/poll/fd_mutex.go` | `fdMutex.{incref,increfAndClose,decref,rwlock,rwunlock}`, `FD.{incref,decref,readLock,readUnlock,writeLock,writeUnlock,readWriteLock,tryReadWriteLock,readWriteUnlock,closing}` | — |
| `internal/poll/fd_poll_runtime.go` | `pollDesc.{init,close,evict,prepare,prepareRead,prepareWrite,wait,waitRead,waitWrite,waitCanceled,pollable}`, `convertErr`, `FD.{SetDeadline,SetReadDeadline,SetWriteDeadline}`, `setDeadlineImpl`, `IsPollDescriptor` | — |
| `os/exec/exec.go` | `Command`, `CommandContext`, `Cmd.{argv,childStdin,childStdout,childStderr,writerDescriptor,Run,Start,watchCtx,Wait,awaitGoroutines,Output,CombinedOutput,StdinPipe,StdoutPipe,StderrPipe,environ,Environ}`, `closeDescriptors`, `dedupEnv`, `dedupEnvCase`, `validateLookPath` | `prefixSuffixSaver`, `addCriticalEnv`, `interfaceEqual`, `Cmd.String` |

### 4.2 Shared Unix / POSIX Layer (6 files — Darwin & Linux)

| File (`.reference/go/src/...`) | In-Scope Functions / Types / Data | Explicitly Out of Scope |
|---|---|---|
| `internal/poll/fd_unix.go` | `FD.{Init,destroy,Close,SetBlocking,Read,Write,Accept,WaitWrite,WriteOnce,RawRead,RawWrite}`, `DupCloseOnExec`, `ignoringEINTRIO` | `Pread`/`Pwrite`, `ReadFrom*`/`WriteTo*`, `ReadMsg*`/`WriteMsg*` |
| `syscall/exec_unix.go` | `SlicePtrFromStrings`, `CloseOnExec`, `SetNonblock`, `forkExec`, `ForkExec`, `StartProcess` | `StringSlicePtr` (deprecated), `Exec` |
| `os/exec_unix.go` | `Process.{wait,pidWait,signal,pidSignal}`, `convertESRCH`, `ProcessState.{userTime,systemTime}` | `findProcess` |
| `os/file_unix.go` | `epipecheck` | unrelated filesystem helpers |
| `runtime/signal_unix.go` | `os_sigpipe`, `signame`, `initsig`, `sigInstallGoHandler`, `sigenable`, `sigdisable`, `sigignore`, `clearSignalHandlers`, `sigpipe`, `sigtrampgo`, `adjustSignalStack`, `adjustSignalStack2`, `sighandler`, `fatalsignal`, `dieFromSignal`, `raisebadsignal`, `ensureSigM`, `noSignalStack`, `sigNotOnStack`, `signalDuringFork`, `badsignal`, `sigfwdgo`, `sigsave`, `msigrestore`, `sigblock`, `unblocksig`, `minitSignals`, `minitSignalStack`, `minitSignalMask`, `unminitSignals`, `blockableSig`, `setGsignalStack`, `restoreGsignalStack`, `signalstack` | `setProcessCPUProfilerTimer`, `setThreadCPUProfilerHz`, `sigprofNonGo*`, `doSigPreempt`, `preemptM`, `ignoreSIGSYS`/`restoreSIGSYS`, `sigpanic`, `setsigsegv` |
| `runtime/sigqueue.go` | `sigsend`, `signal_recv`, `signalWaitUntilIdle`, `signal_enable`, `signal_disable`, `signal_ignore`, `sigInitIgnored`, `signal_ignored` | — |

### 4.3 Target: macOS / Darwin (`darwin_aarch64` — 11 files)

| File (`.reference/go/src/...`) | In-Scope Functions / Types / Data | Explicitly Out of Scope |
|---|---|---|
| `runtime/os_darwin.go` | `semacreate`, `semasleep`, `semawakeup`, `sigNoteSetup`, `sigNoteWakeup`, `sigNoteSleep`, `osinit`, `getCPUCount`, `getPageSize`, `newosproc`, `mpreinit`, `minit`, `unminit`, `mdestroy`, `osyield`, `osyield_no_g`, `setsig`, `setsigstack`, `getsig`, `setSignalstackSP`, `sigaddset`, `sigdelset`, `signalM` | `setProcessCPUProfiler`, `setThreadCPUProfiler`, `validSIGPROF`, `runPerThreadSyscall`, `libpreinit`, `goenvs`, `sysargs` |
| `runtime/defs_darwin_arm64.go` | ABI structs & constants (`keventt`, `timespec`, `usigactiont`, `stackt`, `siginfo`, `pthreadmutex`, `pthreadcond`, `EVFILT_*`, `EV_*`, `MADV_*`, `_SIG*`, `_EINTR`, `_ETIMEDOUT`) + `timespec.setNsec` | — |
| `runtime/mem_darwin.go` | `sysAllocOS`, `sysUnusedOS`, `sysUsedOS`, `sysFreeOS`, `sysFaultOS`, `sysReserveOS`, `sysMapOS`, `needZeroAfterSysUnusedOS` | `sysHugePage*` no-ops |
| `runtime/sys_darwin.go` | `osinit_hack` + Darwin `libSystem` wrapper signatures (`kqueue`, `kevent`, `pipe`, `fcntl`, `sigaction`, `sigprocmask`, `sigaltstack`, `mlock`, `mmap`, `munmap`, `madvise`, `pthread_mutex_*`, `pthread_cond_*`, `pthread_create`, `pthread_self`, `pthread_kill`, `setNonblock`) | `crypto_x509_syscall`, `syscall_syscalln`, `setitimer`, `mach_vm_region`, `proc_regionfilename` |
| `runtime/sys_libc.go` | `libcCall` | — |
| `runtime/signal_darwin.go` | *(Data-only file — 0 functions)* `sigtable` constant/table data (verified via whole-file golden test) | — |
| `runtime/signal_darwin_arm64.go` | Darwin arm64 `sigctxt` register & fault-address accessors (`sigcode`, `sigaddr`, `set_sigcode`, `set_sigaddr`, `r0..r29`/`pc`/`sp`/`lr`; shared `sigpc`/`sigsp`/`siglr`/`preparePanic` live in companion `runtime/signal_arm64.go:55–62`) | unused GPR getters |
| `runtime/netpoll_kqueue.go` | `netpollinit`, `netpollopen`, `netpollclose`, `netpollarm`, `netpollBreak`, `netpoll` | — |
| `runtime/netpoll_kqueue_event.go` | `addWakeupEvent`, `wakeNetpoll`, `isWakeup`, `processWakeupEvent`, `netpollIsPollDescriptor` | — |
| `syscall/forkpipe.go` | `forkExecPipe`, `acquireForkLock`, `releaseForkLock` | — |
| `syscall/exec_libc2.go` | `forkAndExecInChild`, `forkAndExecFailureCleanup` | — |

### 4.4 Target: Linux (`linux_x86_64`, `linux_aarch64` — 13 files)

| File (`.reference/go/src/...`) | In-Scope Functions / Types / Data | Explicitly Out of Scope |
|---|---|---|
| `runtime/os_linux.go` | `futexsleep`, `futexwakeup`, futex constants (`_FUTEX_*`), `getCPUCount`, `newosproc`, `osinit`, `mpreinit`, `minit`, `unminit`, `mdestroy`, `sigprocmask`, `pipe2`, `fcntl`, `setsig`, `setsigstack`, `getsig`, `setSignalstackSP`, `sysSigaction`, `osyield`, `osyield_no_g` | `sysargs`/`sysauxv`, `setitimer`, `timer_create`, `fixSigactionForCgo`, `libpreinit` |
| `runtime/defs_linux_amd64.go` | Linux x86_64 ABI structs & constants (`timespec`, `sigactiont`, `stackt`, `siginfo`, `_SIG*`, `_EINTR`, `_ETIMEDOUT`) + `timespec.setNsec` *(note: epoll defs live in companion `internal/runtime/syscall/linux/defs_linux_amd64.go:27`)* | — |
| `runtime/defs_linux_arm64.go` | Linux arm64 ABI structs & constants (`timespec`, `sigactiont`, `stackt`, `siginfo`, `_SIG*`, `_EINTR`, `_ETIMEDOUT`) + `timespec.setNsec` *(note: epoll defs live in companion `internal/runtime/syscall/linux/defs_linux_arm64.go:27`)* | — |
| `runtime/mem_linux.go` | `sysAllocOS`, `sysUnusedOS`, `sysUsedOS`, `sysFreeOS`, `sysFaultOS`, `sysReserveOS`, `sysMapOS`, `needZeroAfterSysUnusedOS` | `sysHugePage*` |
| `runtime/signal_linux_amd64.go` | Linux x86_64 `sigctxt` accessors (`sigcode`, `sigaddr`, `rip`/`rsp`/regs; shared `sigpc`/`sigsp`/`preparePanic` live in companion `runtime/signal_amd64.go:41–45`) | — |
| `runtime/signal_linux_arm64.go` | Linux arm64 `sigctxt` accessors (`sigcode`, `sigaddr`, `pc`/`sp`/`lr`/regs; shared `sigpc`/`sigsp`/`siglr`/`preparePanic` live in companion `runtime/signal_arm64.go:55–62`) | — |
| `runtime/sigtab_linux_generic.go` | *(Data-only file — 0 functions)* `sigtable` constant/table data (verified via whole-file golden test) | — |
| `runtime/netpoll_epoll.go` | `netpollinit`, `netpollIsPollDescriptor`, `netpollopen`, `netpollclose`, `netpollarm`, `netpollBreak`, `netpoll` | — |
| `runtime/lock_futex.go` | `key32`, `noteclear`, `notewakeup`, `notesleep`, `notetsleep_internal`, `notetsleep`, `notetsleepg`, `semacreate`, `semasleep`, `semawakeup` | `beforeIdle`, `checkTimeouts` |
| `syscall/forkpipe2.go` | `forkExecPipe`, `acquireForkLock`, `releaseForkLock` | — |
| `syscall/exec_linux.go` | `forkAndExecInChild`, `forkAndExecInChild1`, `forkAndExecFailureCleanup`, `os_checkClonePidfd`, `doCheckClonePidfd` | UID/GID namespace helpers (`formatIDMappings`, `writeIDMappings`, `writeSetgroups`, `writeUidGidMappings`) |
| `os/wait_waitid.go` | `Process.blockUntilWaitable` | — |
| `os/pidfd_linux.go` | `ensurePidfd`, `getPidfd`, `pidfdFind`, `Process.pidfdWait`, `Process.pidfdSendSignal`, `pidfdWorks`, `checkPidfd`, `checkClonePidfd` | `ignoreSIGSYS`/`restoreSIGSYS` |

### 4.5 Target: Windows (`windows_x86_64`, `windows_aarch64` — 11 files)

| File (`.reference/go/src/...`) | In-Scope Functions / Types / Data | Explicitly Out of Scope |
|---|---|---|
| `runtime/os_windows.go` | `semacreate`, `semasleep`, `semawakeup`, `osinit`, `getCPUCount`, `getPageSize`, `newosproc`, `createThread`, `mpreinit`, `minit`, `unminit`, `mdestroy`, `exitThread`, `osRelax`, `createHighResTimer`, `initHighResTimer`, `stdcall_no_g`, `write1`, `open`, `closefd`, `read` | `writeConsole*`, `monitorSuspendResume`, `initLongPathSupport`, `goenvs`, `libpreinit` |
| `runtime/os_windows_arm64.go` | Windows arm64 CPU-tick & stack-check helpers (`cputicks`, `checkASM`, etc.; note `nanotime1` is assembly in `runtime/sys_windows_arm64.s:149`) | — |
| `runtime/mem_windows.go` | `sysAllocOS`, `sysUnusedOS`, `sysUsedOS`, `sysFreeOS`, `sysFaultOS`, `sysReserveOS`, `sysMapOS`, `needZeroAfterSysUnusedOS` | `sysHugePage*` |
| `runtime/signal_windows.go` | `initExceptionHandler`, `isAbort`, `isgoexception`, `sigFetchG`, `sigtrampgo`, `exceptionhandler`, `sehhandler`, `firstcontinuehandler`, `lastcontinuehandler`, `winthrow`, `initsig`, `sigenable`, `sigdisable`, `sigignore`, `signame`, `crash`, `dieFromException` | `sigpanic`, `preventErrorDialogs`, `enableWER` |
| `runtime/signal_windows_amd64.go` | Windows x86_64 exception-context helpers *(register context struct defs live in companion `internal/runtime/syscall/windows/defs_windows_amd64.go:68`)* | — |
| `runtime/signal_windows_arm64.go` | Windows arm64 exception-context helpers *(register context struct defs live in companion `internal/runtime/syscall/windows/defs_windows_arm64.go:41`)* | — |
| `runtime/netpoll_windows.go` | `packNetpollKey`, `unpackNetpollSource`, `pollOperationFromOverlappedEntry`, `netpollinit`, `netpollIsPollDescriptor`, `netpollopen`, `netpollclose`, `netpollarm`, `netpollBreak`, `netpoll`, `netpollQueueTimer` | — |
| `syscall/exec_windows.go` | `EscapeArg`, `appendEscapeArg`, `makeCmdLine`, `envSorted`, `createEnvBlock`, `CloseOnExec`, `SetNonblock`, `FullPath`, `normalizeDir`, `joinExeDirAndFName`, `StartProcess` | `Exec` |
| `os/exec_windows.go` | `Process.wait`, `Process.signal`, `processHandle.closeHandle`, `ftToDuration`, `ProcessState.{userTime,systemTime}` | `findProcess`, `commandLineToArgv` |
| `os/file_windows.go` | Windows handle / pipe / stdio wrappers relevant to process & poller handles | unrelated filesystem helpers |
| `internal/poll/fd_windows.go` | IOCP `FD.{Init,destroy,Close,Read,Write,Accept,execIO}` + overlapped operation lifecycle | `Pread`/`Pwrite`, `ReadFrom*`/`WriteTo*`, `ReadMsg*`/`WriteMsg*`, console I/O |

### 4.6 Target: WASI / wasm (`wasm32` — 6 files)

| File (`.reference/go/src/...`) | In-Scope Functions / Types / Data | Explicitly Out of Scope |
|---|---|---|
| `runtime/os_wasip1.go` | WASI syscall wrappers (`exit`, `args_get`, `args_sizes_get`, `clock_time_get`, `environ_get`, `environ_sizes_get`, `fd_write`, `random_get`, `poll_oneoff`, `subscriptionUnion.*`, `write1`, `usleep`, `readRandom`, `walltime`, `nanotime1`) | `libpreinit`, `newosproc0` |
| `runtime/os_wasm.go` | Wasm runtime lifecycle helpers (`osinit`, `minit`, `unminit`, `mpreinit`, `mdestroy`, `osyield`) | JS-bridge helpers |
| `runtime/mem_wasip1.go` | `resetMemoryDataView` *(allocator also references companion `runtime/mem_sbrk.go:61`)* | — |
| `runtime/mem_wasm.go` | `sysAllocOS`, `sysUnusedOS`, `sysUsedOS`, `sysFreeOS`, `sysFaultOS`, `sysReserveOS`, `sysMapOS`, bodyless assembly-backed `currentMemory`/`growMemory` (`runtime/sys_wasm.s:31,37`) | — |
| `runtime/netpoll_wasip1.go` | `netpollinit`, `netpollIsPollDescriptor`, `netpollopen`, `netpollarm`, `netpolldisarm`, `removesub`, `swapsub`, `netpollclose`, `netpollBreak`, `netpoll` | — |
| `runtime/lock_wasip1.go` | `lockVerifyMSize`, `mutexContended`, `lock`, `lock2`, `unlock`, `unlock2`, `noteclear`, `notewakeup`, `notesleep`, `notetsleep`, `notetsleepg`, `sched_yield` | `beforeIdle`, `checkTimeouts` |

### 4.7 Companion Reference Map (Outside the Mandatory 63-File Corpus)

These companion Go files are referenced by the 63 files above when doing a faithful hosted runtime port (they stay outside the mandatory 63-file migration gate, and can be migrated ad-hoc with `with migrate go --raw` as needed):

| Area | Companion Reference Files (`.reference/go/src/...`) |
|---|---|
| Locking, `note`, & scheduler stubs | `runtime/note_other.go:29`, `runtime/lockrank_off.go:23,35`, `runtime/stubs.go:24,31,47,67,221`, `runtime/proc.go:6538,6649,6682` |
| Shared register/signal & atomic helpers | `runtime/signal_arm64.go:55–62`, `runtime/signal_amd64.go:41–45`, `runtime/atomic_pointer.go:32–66`, `internal/runtime/atomic/types.go:518`, `internal/runtime/atomic/atomic_arm64.go:49,91,106` |
| `sync` runtime hooks | `internal/sync/runtime.go:38`, `sync/runtime.go:37–55`, `runtime/proc.go:8025,8041` |
| Process ownership & Darwin wait gap | `os/exec.go:33–54`, `os/exec_posix.go:26`, `os/wait_unimp.go:8–20` |
| Darwin syscall & FD handling | `internal/poll/sys_cloexec.go:18–31`, `syscall/syscall_darwin.go:25,84`, `runtime/sys_darwin_arm64.s:179,436` |
| Linux syscall & defs | `internal/runtime/syscall/linux/defs_linux_{amd64,arm64}.go:27`, `internal/runtime/syscall/linux/syscall_linux.go:25,36`, `internal/syscall/unix/waitid_linux.go:17`, `runtime/sys_linux_arm64.s:657,670` |
| Windows defs & WASI memory | `internal/runtime/syscall/windows/defs_windows_{amd64,arm64}.go`, `runtime/mem_sbrk.go:61`, `runtime/sys_wasm.s:31,37` |

**Inventory summary:** **63 verified Go source files** (61 callable-bearing + 2 data-only signal tables) pinned at commit `1c3a1bac8b14c866d70b330e0229e5555670f577` covering all With targets (`darwin_aarch64`, `linux_x86_64`, `linux_aarch64`, `windows_x86_64`, `windows_aarch64`, `wasm32`/`wasip1`). All 63 files are parsed, listed, and whole-file emitted; every actual in-scope callable is extracted via `--fn` (with golden data-only emission tests for `signal_darwin.go` and `sigtab_linux_generic.go`).

---

## 5. Target Go Grammar & Translation Rules (Tier 1 + Tier 2)

### 5.1 Lexical Layer (`GoLexer.with`)

- **Go's exact 25 keywords:** `break`, `case`, `chan`, `const`, `continue`, `default`, `defer`, `else`, `fallthrough`, `for`, `func`, `go`, `goto`, `if`, `import`, `interface`, `map`, `package`, `range`, `return`, `select`, `struct`, `switch`, `type`, `var`.
- **Automatic Semicolon Insertion (ASI):** Per Go's `go/scanner/scanner.go:825–835, 863, 931–938` and `go/parser/parser.go:352`, emit a synthetic `GTK_SEMI` on newline or EOF (including newlines **inside `/* ... */` block comments** and EOF immediately after comments!) whenever the preceding token is `IDENT`, numeric/rune/string literal, `break`, `continue`, `fallthrough`, `return`, `++`, `--`, `)`, `]`, or `}`, and permit optional semicolons before `)` and `}`.
- **Literals:** decimal/hex (`0x`)/octal (`0`, `0o`)/binary (`0b`) integers with `_` separators, floats (including hex floats `0x1p-2`), interpreted strings `"..."`, raw strings `` `...` ``, rune literals `'x'` / `'\n'` / `'\x00'`.
- **Operators:** Go's full operator set, including `&^` / `&^=` (bit clear, e.g., `internal/poll/fd_mutex.go:90`), `<-` (channel), `:=` (short decl), `...` (variadic / `[...]T`), `++`, `--`.
- **Directives & Comments (all 4 attachment positions):** Preserve `//go:build` (25 occurrences across the 63 files), `//go:linkname` (109), `//go:cgo_import_dynamic` (98), `//go:wasmimport` (10), `//go:nosplit`, `//go:nowritebarrierrec`, etc. across **file-leading, declaration-associated, trailing, and EOF trivia positions** (preventing loss of trailing directive blocks such as `runtime/sys_darwin.go:619–631`) so `GoEmit` surfaces every directive as `// @migrate(directive): ...`.

### 5.2 Tier 1: Mechanical Syntax (`--raw` mode & base of Tier 2)

| Go Construct | Tier 1 (`--raw`) With Output |
|---|---|
| `package runtime` / `import ( ... )` | `// @migrate(package): runtime`, `// @migrate(import): ...` |
| `const ( A = iota; B; C = 1 << iota; D )` | Full **`iota` + implicit repeat expression** evaluation (`const A = 0`, `const B = 1`, `const C = 1 << 2`, `const D = 1 << 3`). |
| `var x T = expr` / `x := expr` | `var x: <T> = <expr>` / `var x = <expr>` (blank `_` handled cleanly) |
| `type Foo struct { a, b uint32; Embedded }` | `type Foo { a: u32, b: u32, /* @migrate(embedded): Embedded */ }` |
| `type Foo uint32` / `type Foo = Bar` | `type Foo = u32` (with `@migrate(defined-type)` note when distinct type semantics apply) |
| `func f(a, b int32) (int32, bool)` | `fn f(a: i32, b: i32) -> (i32, bool):` |
| `func (mp *m) foo(x int64) int32` | `fn m_foo(mp: *mut m, x: i64) -> i32:` in `--raw` (preserving explicit pointer receiver for line-for-line runtime porting) |
| Named returns + naked `return` | Local `var` decls at function top + expanded explicit `return (...)` + `// @migrate(named-return)` |
| Builtin scalar & pointer types | `int8..64`→`i8..64`, `uint8..64`→`u8..64`, `int`→`isize`, `uint`→`usize`, `uintptr`→`usize` *(never hardcoded `i64`/`u64`; emits `@migrate(portability)` whenever `uintptr` interacts with `unsafe.Pointer`, casts, or bitmasks because `usize` is `size_t`, not pointer-sized on 128-bit CHERI / segmented targets per [§4.1 D114](../spec/004_types.md#L7-L14))*, `byte`→`u8`, `rune`→`i32`, `float32/64`→`f32/f64`, `bool`→`bool`, `string`→`str`, `*T`→`*mut T`, `unsafe.Pointer`→`*mut c_void`, `[N]T`→`[N]T`, `[]T`→`[]T` |
| Bodyless foreign & assembly decls | `func foo(a int32) int32` (with `//go:wasmimport`, `//go:linkname`, or assembly body in `.s`, e.g., `runtime/os_wasip1.go:49–54`, `mem_wasm.go:26–27`) → `extern fn` stub + `// @migrate(bodyless-decl)` |
| Generic instantiation & complex types | Generic type instantiations (`atomic.Pointer[g]`, `runtime/runtime2.go:752,756`, `proc.go:634`), computed array lengths & blank struct fields (`runtime2.go:740`), directional channel types (`chan<- T`, `<-chan T`, `os/exec/exec.go:336,339,807`), three-index & chained slices (`s[lo:hi:max]`, `runtime/select.go:134–147`) — all parsed into first-class AST nodes (never dropped!). |
| Closures, method exprs, & type ops | Local function literals, `defer func() { ... }()`, `go func() { ... }()` (`os/exec/exec.go:501,529,661,767`), method expressions & function-valued expressions (`(*FD).Close`, `os/file_unix.go:225`, `runtime/time.go:1104`, `os/file_windows.go:285–287`), type assertions `x.(T)` / `v, ok := x.(T)` and type switches `switch x := v.(type)` (`os/exec/exec.go:552`, `internal/poll/fd_windows.go:1344`), `unsafe.SliceData`/`unsafe.String`/`unsafe.Offsetof` (`fd_windows.go:101`, `os_windows.go:244`, `proc.go:867`). |
| Control flow | `{ ... }`→indented `:`; `if init; cond`→`init` + `if cond:`; `for {}`→`while true:`; `for cond {}`→`while cond:`; simple `for i := 0; i < n; i++`→`for i in 0..n:`; general 3-clause `for` (including parallel assignment & multi-variable post-stmts `a, b = c, d` per `proc.go:8096`, `sema.go:700`)→`init; while cond: ...` (flagging `continue`); `for range` including **range over integer** (`for range n`, `os_windows.go:795`)→`for ... in ...:`; tagged `switch` (including **mid-switch `default`** & `fallthrough` per `lock_spinbit.go:144–147`, `netpoll_windows.go:256`)→`match`; **tagless `switch { case c: ... }`**→`if / else if / else`; `select`→`select await:`; `defer`→`defer` (flagging `defer` in loop); `label:`/`goto`/`break label`/`continue label` (`sigqueue.go:98–117`, `lock_spinbit.go:193,215,354,393`) preserved |
| Operators & Go's 5 binary precedence levels | Prec 5: `* / % << >> & &^` (`a & (~b)`); Prec 4: `+ - \| ^`; Prec 3: `== != < <= > >=`; Prec 2: `&&` (`and`); Prec 1: `\|\|` (`or`). Unary: `!`→`not`, `^`→`~`, `*p`, `&x`, `<-ch`. `x++`→`x += 1`, `x &^=`→`x = x & (~...)`. |
| Header composite-literal disambiguation | **Expression-depth-sensitive disambiguation** (`expr_lev < 0` at top level of `if`/`for`/`switch` headers, reset inside `(...)` / `[...]`, matching `go/parser/parser.go:1750–1755`) so `if x == Foo {` parses `{` as block opener while `if unsafe.Sizeof(sigactiont{}.sa_mask) ... {` (`runtime/os_linux.go:535`) parses `sigactiont{}` cleanly! |
| Unambiguous type conversions | `int32(x)`, `uintptr(x)`, `(*m)(p)`, `unsafe.Pointer(x)` → `x as i32` / `p as *mut m`; ambiguous `Ident(x)` left as call. Original Go `int`/`uint`/`uintptr` and defined-type names remain preserved in the AST until emission so pre-rewrite portability analysis sees exact Go types. |

### 5.3 Tier 2: Conservative Semantic Translations (Default mode; disabled under `--raw`)

Driven by `GoAnalyze.with`'s scoped binding & rewrite-eligibility pass — **apply a destructive rewrite only when local declarations, return paths, and uses unambiguously establish its meaning**; otherwise preserve the original Go tuple/slice/expression and emit a specific `@migrate` marker (preventing silent semantic loss per Laws 7 and 14):

| Go Idiom | Conservative Eligibility Rule & Tier 2 With Output |
|---|---|
| `(T, error)` return + `v, err := f(); if err != nil { return ..., err }` | Rewrite to `-> Result[T, Error]` + `?` **only** when error return paths do not also return meaningful partial progress (never collapsing `(n, err)` partial-write results like `internal/poll/fd_unix.go:379–403` into `Err(err)`! Preserve `(usize, Option[Error])` / tuple + `@migrate(partial-result)` when ambiguous). |
| `(T, bool)` return | Rewrite to `-> Option[T]` **only** when the bool strictly encodes value presence (`(zero/nil, false)` vs `(v, true)`). **Never** collapse non-optional pairs such as `(gp, inheritTime)` (`runtime/proc.go:7650–7668`) or two-bool `(selected, received)` (`runtime/chan.go:521–524`) — preserve tuple + `@migrate(tuple-bool)` instead! Flag borrowed-map `Option[&V]` vs owned `V` per D22. |
| Visibility & naming | Exported PascalCase decls/fields gain `pub` + `snake_case` conversion (`@migrate` note on renamed exports) |
| Method receivers (`func (p Point) M()` / `func (p *Point) M()`) | `impl Point:` with `fn m(self: &Self)` (value receiver) and `mut fn m()` (pointer receiver) |
| Slices & maps | Rewrite `[]T` → `List[T]` (`make`, `append`) **only** when locally owned/unaliased; preserve slice views + `@migrate(slice-aliasing)` when code creates shared-backing or 3-index sub-slices (`runtime/select.go:134–136`)! `map[K]V` → `HashMap[K, V]`, `m[k]` → `m.get(k)`, `m[k] = v` → `m.insert(k, v)`, `delete(m, k)` → `m.remove(k)` |
| Concurrency | `go f()` → With bare task expression (`f()` / structured task per [014_concurrency.md:404–413](../spec/014_concurrency.md#L404-L413)) + `@migrate(concurrency)` disposition/ownership note (NOT `spawn f()`); `make(chan T, n)` → `let (tx, rx) = chan[T](n)` — **with an explicit `// @migrate(unbuffered-chan)` compatibility marker on `cap == 0` / omitted cap** (since `os/exec/exec.go:792–811` relies on unbuffered rendezvous, which lands in Runtime Phase 2 after M3!); `ch <- v` → `tx.send(v)`, `<-ch` → `rx.recv()`, `close(ch)` → `tx.close()`, `sync.Mutex` / `sync.WaitGroup` / `context.Context` → With `std.sync` / `await_all` / `Context` + `@migrate` notes |
| Error types (`Error() string`) | `impl Error for T: fn display(self: &Self) -> str: ...` (matching `lib/std/traits.with:159–161` `Error` trait `display` + optional `source`, NOT `message()`); `errors.New(s)` → `Error.new(s)` |
| Common Go stdlib calls | `strings.*` → `str` methods, `strconv.Itoa/Atoi` → `.to_string()` / `.parse_int()`, `fmt.Println/Printf/Sprintf` → `print` / `f"..."`, `os.*` → `std.fs` / `std.process`, `import` mapping table |
| Struct embedding & `init()` | Explicit field + `@migrate(embedding)` delegation note; `func init()` flagged with `@migrate(init)` |

---

## 6. Loud `@migrate` & Pre-Rewrite Portability Marker Contract (Law 7)

Every emitted file/function obeys two strict rules: **no Go construct is ever silently discarded**, and **portability analysis runs on the original Go AST types in BOTH `--raw` and Tier 2 modes *before* Tier 2 renames or rewrites anything** (crucial because Go defines 8-byte wasm `uintptr` at `cmd/internal/sys/arch.go:259–264` and separate 32-bit WASI pointer args at `runtime/os_wasip1.go:19–24`, whereas With `wasm32` uses 4-byte pointers and `usize`).

| Situation | Emitted Marker |
|---|---|
| Unparsed / unsupported Go syntax (every line `//`-prefixed!) | `// @migrate(unsupported): <verbatim Go source>` |
| Go compiler directive (`//go:build`, `//go:linkname`, `//go:cgo_import_dynamic`, `//go:wasmimport`, `//go:nosplit`, including trailing/EOF blocks) | `// @migrate(directive): //go:...` |
| Tier 3 constructs (`interface{}`/`any`, `reflect`, implicit interface `impl`, CGo, `go:embed`, `recover()`) | `// @migrate(<kind>): <short actionable note>` |
| GC / runtime magic (`KeepAlive`, `goyield`, `mcall`, `systemstack`, weak GC-kept runtime refs like `runtime2.go:743–771`) | `// @migrate(runtime-gc): <call or ref>` |
| `defer` inside a loop (function-scoped in Go vs. block-scoped in With) | `// @migrate(defer-in-loop): Go defer runs at fn exit, With defer runs at block exit` |
| `continue` inside a general 3-clause `for` lowered to `while` | `// @migrate(for-continue): verify post-stmt executes on continue` |
| Unbuffered `make(chan T)` / `make(chan T, 0)` emitted before Runtime Phase 2 | `// @migrate(unbuffered-chan): Go unbuffered rendezvous; requires 017 Phase 2 chan(0)` |
| Pointer arithmetic / `unsafe.Pointer` / `uintptr` casts | `// @migrate(unsafe): verify alignment & lifetime` |
| Width / MMU / CHERI / platform portability hazards: `uintptr` bit-packing or casts (incl. Go 8B wasm vs With 4B `wasm32`), sentinel+pointer state machines (`lock_sema.go:23–42`, `netpoll.go:98–101`), address-derived lock order/hashing, mixed-width atomics/`atomic.Uint64`/`Cas64`/shifts/layout calcs, Windows completion keys & overlapped ops (`netpoll_windows.go:35–78`), WASI integer pointer reconstruction (`netpoll_wasip1.go:145–146`), `mmap`/`mprotect`/`sigaltstack` | `// @migrate(portability): verify 8/16/32/64/128-bit CHERI & non-MMU gating (017-runtime-architecture.md §3.0)` |
| Ambiguous Tier 2 `(T, bool)` / `(T, error)` / aliased `[]T` preserved untouched, embedded structs, `fallthrough`, type switches/assertions, named/naked returns | `// @migrate(<kind>): <short actionable note>` |

Note on `src-no-comments`: `src/compiler/Go*.with` itself contains **zero** non-doc prose comments (`AGENTS.md`); `// @migrate(...)` strings exist only in *emitted draft output* for the human/agent finishing the port.

---

## 7. Implementation Plan (Landed Before `017-runtime-architecture.md`)

All three milestones below land **before** beginning [017-runtime-architecture.md](017-runtime-architecture.md) Phase 0, built TDD-first (failing tests before code, Codex-reviewed at each bite, blessed by `:gate` and one battery at the top of the stack). **Extraction coverage rule (Laws 7 & 10):** A migration run that collapses an entire requested `--fn` into `GNK_UNSUPPORTED_*` MUST FAIL its extraction coverage gate — zero crashes and zero leaks alone are never sufficient.

| Milestone | Scope | Verification Gate |
|---|---|---|
| **M1 — Core Frontend (`GoToken`, `GoLexer`, `GoAst`, `GoParser`)** | Pure-With lexer (25 keywords, full Go operators/literals, exact ASI incl. block-comment newlines & EOF, all 4 directive trivia positions) and flat pool-backed parser covering all constructs in §5.1–§5.2 (incl. generic instantiations, 3-index slices, directional channels, closures, method exprs, type assertions/switches, parallel assigns, range-over-int, labeled control flow, mid-switch `default`, bodyless foreign/asm decls, expression-depth header disambiguation, and delimiter-balanced forward-progress recovery). | Pin & verify machine-readable 63-file inventory (`1c3a1bac8b14c866d70b330e0229e5555670f577`); TDD unit tests for ASI, block-comment newlines, all 5 precedence levels, `iota` + implicit repeat, depth-sensitive header literals (`os_linux.go:535`), trailing EOF directives (`sys_darwin.go:619–631`), balanced multiline recovery, and synthetic non-corpus Go fixtures; parse all **63 in-scope files** with 0 crashes, `WITH_DEBUG_ALLOC=1` (`leak count=0`), and every actual in-scope callable + both data-only tables discovered accurately. |
| **M2 — Tier 1 Emitter, Pre-Rewrite Portability, & CLI (`GoAnalyze` base, `GoEmit --raw`, `with migrate go`)** | Dispatch Go **before** C state in `src/main.with`/`src/Migrate.with`/`DriverOptions.with` with a strict Go argument parser; register a dedicated self-hosted Go migration test lane in `build.with`. Support `--fn` (with loud ambiguity diagnostics), recursive `--with-deps`, `--list`, `--raw`, `-o`, `--stats`, `--diff`, multiline `//`-prefixed recovery, and pre-rewrite `@migrate(portability)` markers. | Golden-output tests + CLI edge-case tests (missing values, ambiguous `--fn`, repeated `init()`, C dir named `go`, `.go` as `-o`, overwriting input, stdout/stderr separation); extract **every actual in-scope callable across all 61 callable files** with zero whole-function `UnsupportedNode` collapses + golden whole-file emission tests for both data-only tables (`signal_darwin.go`, `sigtab_linux_generic.go`); `WITH_DEBUG_ALLOC=1` (`leak count=0`); C `with migrate` regression suite untouched. |
| **M3 — Conservative Tier 2 Semantic Rewrites (Default Mode)** | Implement `GoAnalyze` scoped binding & rewrite-eligibility pass + §5.3 on top of M1–M2: conservative `(T, error) -> Result` + `?` (preserving partial `(n, err)`), conservative `(T, bool) -> Option` (preserving `(gp, false)` / `(selected, received)`), `pub`/`snake_case`, `impl` method receivers, conservative `List`/`HashMap` (preserving aliased/3-index slices), bare-task concurrency + `chan(0)` compatibility marker, `impl Error` (`display`), stdlib mappings, pre-Tier-2 portability analysis in both modes, and loud Tier 3 `@migrate` flags. | TDD golden tests for every Tier 2 transform **plus negative preservation tests** proving `(gp, false)`, `(selected, received)`, `(n, err)`, and 3-index aliased slices are NOT corrupted; portability markers verified identical before Tier 2 rewrites; `WITH_DEBUG_ALLOC=1` (`leak count=0`), `ceremony_census`, `src/main build :gate` (including dedicated Go migration lane), and full pinned-seed `battery` on the stack top before merge. |

*(Ongoing during `017-runtime-architecture.md`: any Go syntax/emitter quirk discovered while porting a runtime function gets a small targeted fix + regression fixture in `with migrate go` first.)*

---

## 8. Mission Fit (`docs/mission.md`)

- **Law 1 (The compiler never asks for what it already knows).** *Test: does this make the programmer state something the compiler can establish, or something with no consequence?* Automating Tier 1 syntax + Tier 2 idiomatic rewrites removes pure mechanical drudgery while keeping zero-GC ownership decisions explicit where human judgment is required.
- **Law 3 (One owner per fact).** *Test: do two stages work this out, or does a stage decide something it doesn't own?* Clean stage separation: `GoLexer` owns tokens + ASI, `GoParser` owns syntax + `UnsupportedNode` recovery, `GoEmit` owns Tier 1 (`--raw`) and Tier 2 emission + `@migrate` markers; C migration (`CiMigrate.with`) remains completely untouched.
- **Law 7 (Fail loudly or do the work; never produce a plausible wrong thing).** *Test: did I make the success condition true by doing the work, or by redefining it?* Best-effort mode never silently drops code or fabricates a wrong semantic rewrite — every unhandled construct, Tier 3 feature, or GC assumption emits a verbatim `// @migrate(...)` marker and is counted by `--stats`.
- **Law 8 (The toolchain absorbs the environment, within a boundary).** *Test: does carrying this remove an environmental dependency from an ordinary build, or does it just add a tool?* 100% pure With inside the compiler binary — zero external Go toolchain (`go/parser`, `gofmt`) required at runtime.
- **Law 9 (Delete the old route once the better one exists).** *Test: is this route still the unique way to say something, or a habit?* Replaces the unused `src/Migrate.with` stub with a real language-migrator dispatch architecture reusable for future language migrators.
- **Law 10 (The mission is tested, not described).** *Test: what program would fail if this rule were quietly lost? If there is none, write it before the rule lands.* Every ASI rule, precedence level, `iota` expansion, Tier 2 rewrite, `UnsupportedNode` fallback, and all 63 cross-target `.reference/go/src/` files have automated tests verified under `WITH_DEBUG_ALLOC=1`.
- **Law 13 (Meaning belongs to the compiler; presentation belongs to the formatter).** *Test: does this change what the program means, or only how it looks?* Emitted With targets clean, canonical With syntax (runnable through `with fmt` once finished) without conflating Tier 1 structural translation (`--raw`) with Tier 2 semantic rewriting.
- **Law 14 (Implicit work preserves every guarantee the operation leaves intact).** *Test: What can the caller observe, rely on, or still do before and after? For every difference, where did the program authorize it?* Explicitly flagging `defer`-in-loop, `continue`-in-3-clause-`for`, `//go:` directives, borrowed-map `Option[&V]` vs owned `V`, and GC assumptions ensures semantic differences between Go and With are always surfaced, never hidden.
