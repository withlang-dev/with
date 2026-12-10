# Exact Machine-Verified D179 Carrier Detachment Sites on `origin/main` (`160979461`)

- **Total deduplicated `(file, line, col, binding_form, binding_name, orig_type -> new_type)` sites:** `501`
- **Total unique source locations `(file, line, col)`:** `501`
- **Scope:** unannotated `let` and `var` bindings (simple, destructuring, and `let ... else`) only; `match` arms, `if let`, `for` variables, closure captures, and inferred returns are excluded.

## Summary Tables (100% Mutually Exclusive)

### By Area × Outer Carrier

| Area | `Option` | `Result` | Tuple | Total Sites | Unique Locations |
|---|---:|---:|---:|---:|---:|
| `src/` | 418 | 0 | 0 | **418** | 418 |
| `lib/` | 5 | 0 | 0 | **5** | 5 |
| `test/compile_errors/` | 8 | 0 | 8 | **16** | 16 |
| `test/ (other)` | 49 | 0 | 13 | **62** | 62 |
| **Total** | **480** | **0** | **21** | **501** | **501** |

### By Area × Mutually-Exclusive Leaf Kind

| Area | Plain-bits only | `str` only | Mixed (plain-bits + `str`) | Partial (keeps view) | Other | Total |
|---|---:|---:|---:|---:|---:|---:|
| `src/` | 383 | 35 | 0 | 0 | 0 | **418** |
| `lib/` | 5 | 0 | 0 | 0 | 0 | **5** |
| `test/compile_errors/` | 13 | 3 | 0 | 0 | 0 | **16** |
| `test/ (other)` | 39 | 17 | 6 | 0 | 0 | **62** |
| **Total** | **440** | **55** | **6** | **0** | **0** | **501** |

### By Area × Binding Form

| Area | `let` | `var` | `let` destructure | `var` destructure | `let ... else` | `var ... else` | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| `src/` | 416 | 2 | 0 | 0 | 0 | 0 | **418** |
| `lib/` | 5 | 0 | 0 | 0 | 0 | 0 | **5** |
| `test/compile_errors/` | 10 | 0 | 4 | 0 | 2 | 0 | **16** |
| `test/ (other)` | 52 | 0 | 10 | 0 | 0 | 0 | **62** |
| **Total** | **483** | **2** | **14** | **0** | **2** | **0** | **501** |

## Complete Deduplicated Site List

| # | Area | Location | Form | Binding | Transition | Leaf Bucket |
|---:|---|---|---|---|---|---|
| 1 | `lib/` | `lib/std/iter.with:59:9` | `let` | `item` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 2 | `lib/` | `lib/std/sync.with:216:9` | `let` | `old` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 3 | `lib/` | `lib/std/sync.with:225:9` | `let` | `value` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 4 | `lib/` | `lib/std/sync.with:344:9` | `let` | `old` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 5 | `lib/` | `lib/std/sync.with:353:9` | `let` | `value` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 6 | `src/` | `src/Analysis.with:76:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 7 | `src/` | `src/Analysis.with:78:5` | `let` | `spec` | `Option[&str]` → `Option[str]` | str only |
| 8 | `src/` | `src/Analysis.with:243:13` | `let` | `mapped_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 9 | `src/` | `src/Analysis.with:244:13` | `let` | `mapped_fn` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 10 | `src/` | `src/Analysis.with:249:13` | `let` | `mapped_impl` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 11 | `src/` | `src/Analysis.with:518:5` | `let` | `typed` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 12 | `src/` | `src/Analysis.with:519:5` | `let` | `resolved` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 13 | `src/` | `src/Analysis.with:775:9` | `let` | `sig_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 14 | `src/` | `src/Analysis.with:779:9` | `let` | `mono_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 15 | `src/` | `src/Analysis.with:813:9` | `let` | `final_sig_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 16 | `src/` | `src/Analysis.with:815:9` | `let` | `final_mono_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 17 | `src/` | `src/Analysis.with:1119:13` | `let` | `mapped` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 18 | `src/` | `src/Analysis.with:2344:9` | `let` | `prov` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 19 | `src/` | `src/AnalysisResolution.with:71:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 20 | `src/` | `src/AnalysisResolution.with:98:9` | `let` | `node_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 21 | `src/` | `src/AnalysisResolution.with:100:9` | `let` | `callable` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 22 | `src/` | `src/AnalysisResolution.with:129:17` | `let` | `arg_ty` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 23 | `src/` | `src/AnalysisResolution.with:270:9` | `let` | `decl` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 24 | `src/` | `src/AnalysisResolution.with:339:5` | `let` | `recv_ty` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 25 | `src/` | `src/Ast.with:1822:9` | `let` | `index` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 26 | `src/` | `src/Ast.with:1834:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 27 | `src/` | `src/Ast.with:1968:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 28 | `src/` | `src/Ast.with:1975:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 29 | `src/` | `src/Ast.with:2523:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 30 | `src/` | `src/Ast.with:2545:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 31 | `src/` | `src/Ast.with:2579:9` | `let` | `v` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 32 | `src/` | `src/Ast.with:2721:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 33 | `src/` | `src/Ast.with:2734:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 34 | `src/` | `src/Ast.with:2748:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 35 | `src/` | `src/Ast.with:2766:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 36 | `src/` | `src/Ast.with:2813:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 37 | `src/` | `src/Ast.with:2832:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 38 | `src/` | `src/Ast.with:2921:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 39 | `src/` | `src/BuildGraphCache.with:62:5` | `let` | `snapshot` | `Option[&str]` → `Option[str]` | str only |
| 40 | `src/` | `src/BuildGraphCache.with:177:9` | `let` | `memoized` | `Option[&str]` → `Option[str]` | str only |
| 41 | `src/` | `src/BuildGraphCache.with:184:13` | `let` | `hit` | `Option[&str]` → `Option[str]` | str only |
| 42 | `src/` | `src/BuildGraphCache.with:647:5` | `let` | `memoized` | `Option[&str]` → `Option[str]` | str only |
| 43 | `src/` | `src/BuildGraphMaterialize.with:181:9` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 44 | `src/` | `src/CCodegen.with:1266:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 45 | `src/` | `src/CCodegen.with:1315:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 46 | `src/` | `src/CCodegen.with:1588:9` | `let` | `entry_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 47 | `src/` | `src/CCodegen.with:2706:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 48 | `src/` | `src/CCodegen.with:2774:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 49 | `src/` | `src/CCodegen.with:2813:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 50 | `src/` | `src/CCodegen.with:2886:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 51 | `src/` | `src/CCodegen.with:3227:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 52 | `src/` | `src/CCodegen.with:3231:9` | `let` | `populated` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 53 | `src/` | `src/CCodegen.with:4502:9` | `let` | `raw` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 54 | `src/` | `src/CCodegen.with:4511:9` | `let` | `raw` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 55 | `src/` | `src/CCodegen.with:5047:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 56 | `src/` | `src/CCodegen.with:5150:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 57 | `src/` | `src/CCodegen.with:5159:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 58 | `src/` | `src/CCodegen.with:9703:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 59 | `src/` | `src/CCodegen.with:11140:9` | `let` | `done` | `Option[&str]` → `Option[str]` | str only |
| 60 | `src/` | `src/CImport.with:4196:9` | `let` | `slot` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 61 | `src/` | `src/CImport.with:4200:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 62 | `src/` | `src/CImport.with:4289:13` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 63 | `src/` | `src/CImport.with:4338:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 64 | `src/` | `src/CImport.with:4366:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 65 | `src/` | `src/CImport.with:6565:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 66 | `src/` | `src/CImport.with:6630:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 67 | `src/` | `src/CImport.with:15205:9` | `let` | `value` | `Option[&str]` → `Option[str]` | str only |
| 68 | `src/` | `src/CImport.with:15231:5` | `let` | `old` | `Option[&str]` → `Option[str]` | str only |
| 69 | `src/` | `src/CImport.with:15309:9` | `let` | `value` | `Option[&str]` → `Option[str]` | str only |
| 70 | `src/` | `src/CImport.with:16321:5` | `let` | `recorded` | `Option[&str]` → `Option[str]` | str only |
| 71 | `src/` | `src/CImport.with:16325:5` | `let` | `rewrapped` | `Option[&str]` → `Option[str]` | str only |
| 72 | `src/` | `src/CImport.with:16332:9` | `let` | `constant` | `Option[&str]` → `Option[str]` | str only |
| 73 | `src/` | `src/CImport.with:17281:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 74 | `src/` | `src/CImport.with:17288:5` | `let` | `indexed` | `Option[&str]` → `Option[str]` | str only |
| 75 | `src/` | `src/CImport.with:17296:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 76 | `src/` | `src/CImport.with:17305:5` | `let` | `indexed` | `Option[&str]` → `Option[str]` | str only |
| 77 | `src/` | `src/CImport.with:22031:5` | `let` | `cached` | `Option[&str]` → `Option[str]` | str only |
| 78 | `src/` | `src/CiMigrate.with:3780:17` | `let` | `fi_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 79 | `src/` | `src/Codegen.with:770:13` | `let` | `fn_raw` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 80 | `src/` | `src/Codegen.with:771:13` | `let` | `fn_cg` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 81 | `src/` | `src/Codegen.with:832:13` | `let` | `fn_ty_raw` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 82 | `src/` | `src/Codegen.with:833:13` | `let` | `fn_ty_cg` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 83 | `src/` | `src/Codegen.with:970:13` | `let` | `cg` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 84 | `src/` | `src/Codegen.with:974:17` | `let` | `raw` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 85 | `src/` | `src/Codegen.with:1488:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 86 | `src/` | `src/Codegen.with:1539:9` | `let` | `spec` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 87 | `src/` | `src/Codegen.with:1600:13` | `let` | `slot` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 88 | `src/` | `src/Codegen.with:1645:17` | `let` | `zsp` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 89 | `src/` | `src/Codegen.with:1657:13` | `let` | `sp` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 90 | `src/` | `src/Codegen.with:1689:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 91 | `src/` | `src/Codegen.with:1771:13` | `let` | `declared` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 92 | `src/` | `src/Codegen.with:1887:9` | `let` | `u` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 93 | `src/` | `src/Codegen.with:1983:9` | `let` | `ridx` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 94 | `src/` | `src/Codegen.with:2055:9` | `let` | `base_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 95 | `src/` | `src/Codegen.with:2410:9` | `let` | `direct` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 96 | `src/` | `src/Codegen.with:2415:13` | `let` | `alias` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 97 | `src/` | `src/Codegen.with:2421:9` | `let` | `direct` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 98 | `src/` | `src/Codegen.with:2426:13` | `let` | `alias` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 99 | `src/` | `src/Codegen.with:2450:9` | `let` | `direct` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 100 | `src/` | `src/Codegen.with:2455:13` | `let` | `cg` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 101 | `src/` | `src/Codegen.with:2461:9` | `let` | `direct` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 102 | `src/` | `src/Codegen.with:2466:13` | `let` | `alias` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 103 | `src/` | `src/Codegen.with:2472:9` | `let` | `direct` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 104 | `src/` | `src/Codegen.with:2477:13` | `let` | `alias` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 105 | `src/` | `src/Codegen.with:2530:13` | `let` | `alias_known` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 106 | `src/` | `src/Codegen.with:2533:13` | `let` | `aps` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 107 | `src/` | `src/Codegen.with:2536:13` | `let` | `alt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 108 | `src/` | `src/Codegen.with:2665:25` | `let` | `alias_known` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 109 | `src/` | `src/Codegen.with:2797:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 110 | `src/` | `src/Codegen.with:2805:9` | `let` | `bp_start_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 111 | `src/` | `src/Codegen.with:3315:17` | `let` | `impl_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 112 | `src/` | `src/Codegen.with:3614:9` | `let` | `de_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 113 | `src/` | `src/Codegen.with:3621:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 114 | `src/` | `src/Codegen.with:3625:13` | `let` | `bp_ty` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 115 | `src/` | `src/Codegen.with:3630:9` | `let` | `et_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 116 | `src/` | `src/Codegen.with:3635:9` | `let` | `al_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 117 | `src/` | `src/Codegen.with:3872:13` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 118 | `src/` | `src/Codegen.with:3877:17` | `let` | `canon_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 119 | `src/` | `src/Codegen.with:3938:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 120 | `src/` | `src/Codegen.with:4040:9` | `let` | `mono_base_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 121 | `src/` | `src/Codegen.with:4041:9` | `let` | `tp_start_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 122 | `src/` | `src/Codegen.with:4042:9` | `let` | `tp_count_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 123 | `src/` | `src/Codegen.with:4330:13` | `let` | `enum_sym_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 124 | `src/` | `src/Codegen.with:4428:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 125 | `src/` | `src/Codegen.with:4458:13` | `let` | `first` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 126 | `src/` | `src/Codegen.with:4481:9` | `let` | `alias` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 127 | `src/` | `src/Codegen.with:4766:9` | `let` | `gs` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 128 | `src/` | `src/Codegen.with:4906:21` | `let` | `nested_bits` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 129 | `src/` | `src/Codegen.with:5676:9` | `let` | `path_opt` | `Option[&str]` → `Option[str]` | str only |
| 130 | `src/` | `src/Codegen.with:6076:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 131 | `src/` | `src/Codegen.with:6436:13` | `let` | `specialization` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 132 | `src/` | `src/Codegen.with:6814:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 133 | `src/` | `src/Codegen.with:7156:13` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 134 | `src/` | `src/Codegen.with:7157:13` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 135 | `src/` | `src/Codegen.with:7212:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 136 | `src/` | `src/Codegen.with:7244:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 137 | `src/` | `src/Codegen.with:7276:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 138 | `src/` | `src/Codegen.with:7317:13` | `let` | `tid_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 139 | `src/` | `src/Codegen.with:7320:9` | `let` | `struct_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 140 | `src/` | `src/Codegen.with:7339:9` | `let` | `struct_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 141 | `src/` | `src/Codegen.with:7354:13` | `let` | `tid_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 142 | `src/` | `src/Codegen.with:7359:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 143 | `src/` | `src/Codegen.with:7377:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 144 | `src/` | `src/Codegen.with:7392:13` | `let` | `tid_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 145 | `src/` | `src/Codegen.with:7395:9` | `let` | `struct_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 146 | `src/` | `src/Codegen.with:7413:13` | `let` | `tid_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 147 | `src/` | `src/Codegen.with:7416:9` | `let` | `struct_hit` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 148 | `src/` | `src/Codegen.with:7466:9` | `let` | `cached` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 149 | `src/` | `src/Codegen.with:7473:13` | `let` | `gs_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 150 | `src/` | `src/Codegen.with:7479:13` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 151 | `src/` | `src/Codegen.with:7507:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 152 | `src/` | `src/Codegen.with:7570:13` | `let` | `recorded_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 153 | `src/` | `src/Codegen.with:7571:13` | `let` | `fallback_recorded_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 154 | `src/` | `src/Codegen.with:7582:9` | `let` | `cached_value` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 155 | `src/` | `src/Codegen.with:7583:9` | `let` | `cached_type` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 156 | `src/` | `src/Codegen.with:7626:9` | `let` | `specialization` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 157 | `src/` | `src/Codegen.with:7811:17` | `let` | `dfv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 158 | `src/` | `src/Codegen.with:7812:17` | `let` | `dft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 159 | `src/` | `src/Codegen.with:8266:13` | `let` | `gd_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 160 | `src/` | `src/CodegenDispatch.with:87:17` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 161 | `src/` | `src/CodegenDispatch.with:263:21` | `let` | `de_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 162 | `src/` | `src/CodegenDispatch.with:395:9` | `let` | `fn_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 163 | `src/` | `src/CodegenDispatch.with:478:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 164 | `src/` | `src/CodegenDispatch.with:1082:9` | `let` | `existing` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 165 | `src/` | `src/CodegenDispatch.with:1096:9` | `let` | `known` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 166 | `src/` | `src/CodegenDispatch.with:1127:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 167 | `src/` | `src/CodegenDispatch.with:1366:9` | `let` | `enum_sym_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 168 | `src/` | `src/CodegenDispatch.with:1368:13` | `let` | `et_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 169 | `src/` | `src/CodegenDispatch.with:1396:9` | `let` | `cur_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 170 | `src/` | `src/CodegenDispatch.with:1519:9` | `let` | `base_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 171 | `src/` | `src/CodegenDispatch.with:1544:9` | `let` | `cur_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 172 | `src/` | `src/CodegenDispatch.with:1629:25` | `let` | `bp_existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 173 | `src/` | `src/CodegenDispatch.with:1671:17` | `let` | `idx_ptr_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 174 | `src/` | `src/CodegenDispatch.with:1678:21` | `let` | `idx_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 175 | `src/` | `src/CodegenDispatch.with:1889:21` | `let` | `ptr_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 176 | `src/` | `src/CodegenDispatch.with:1893:25` | `let` | `ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 177 | `src/` | `src/CodegenDispatch.with:1911:21` | `let` | `ab_ptr_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 178 | `src/` | `src/CodegenDispatch.with:1915:25` | `let` | `ab_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 179 | `src/` | `src/CodegenDispatch.with:1939:13` | `let` | `fv_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 180 | `src/` | `src/CodegenDispatch.with:2022:13` | `let` | `ssa_value` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 181 | `src/` | `src/CodegenDispatch.with:2059:17` | `let` | `value_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 182 | `src/` | `src/CodegenDispatch.with:2085:17` | `let` | `ptr_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 183 | `src/` | `src/CodegenDispatch.with:2105:13` | `let` | `bp_proj` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 184 | `src/` | `src/CodegenDispatch.with:2111:17` | `let` | `indirect_value_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 185 | `src/` | `src/CodegenDispatch.with:3514:13` | `let` | `sat_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 186 | `src/` | `src/CodegenDispatch.with:3515:13` | `let` | `sat_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 187 | `src/` | `src/CodegenDispatch.with:3924:9` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 188 | `src/` | `src/CodegenDispatch.with:3925:9` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 189 | `src/` | `src/CodegenDispatch.with:4173:9` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 190 | `src/` | `src/CodegenDispatch.with:4174:9` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 191 | `src/` | `src/CodegenDispatch.with:4199:9` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 192 | `src/` | `src/CodegenDispatch.with:4200:9` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 193 | `src/` | `src/CodegenDispatch.with:4215:9` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 194 | `src/` | `src/CodegenDispatch.with:4272:13` | `let` | `enum_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 195 | `src/` | `src/CodegenDispatch.with:4348:9` | `let` | `entry_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 196 | `src/` | `src/CodegenDispatch.with:4490:13` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 197 | `src/` | `src/CodegenDispatch.with:4491:13` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 198 | `src/` | `src/CodegenDispatch.with:4525:13` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 199 | `src/` | `src/CodegenDispatch.with:4526:13` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 200 | `src/` | `src/CodegenDispatch.with:4788:13` | `let` | `inst_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 201 | `src/` | `src/CodegenDispatch.with:4790:17` | `let` | `inst_idx` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 202 | `src/` | `src/CodegenDispatch.with:4798:9` | `let` | `et_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 203 | `src/` | `src/CodegenDispatch.with:5347:17` | `let` | `place_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 204 | `src/` | `src/CodegenDispatch.with:5365:17` | `let` | `base_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 205 | `src/` | `src/CodegenDispatch.with:5615:13` | `let` | `enum_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 206 | `src/` | `src/CodegenDispatch.with:5621:9` | `let` | `dfv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 207 | `src/` | `src/CodegenDispatch.with:5622:9` | `let` | `dft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 208 | `src/` | `src/CodegenDispatch.with:5655:9` | `let` | `sig_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 209 | `src/` | `src/CodegenDispatch.with:5656:9` | `let` | `sym_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 210 | `src/` | `src/CodegenDispatch.with:6866:9` | `let` | `dfv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 211 | `src/` | `src/CodegenDispatch.with:6867:9` | `let` | `dft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 212 | `src/` | `src/CodegenDispatch.with:7236:9` | `let` | `trait_idx_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 213 | `src/` | `src/CodegenDispatch.with:7356:13` | `let` | `indirect_ty` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 214 | `src/` | `src/CodegenDispatch.with:7443:21` | `let` | `indirect_dst_ty` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 215 | `src/` | `src/CodegenDispatch.with:7447:17` | `let` | `dst_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 216 | `src/` | `src/CodegenDispatch.with:7565:21` | `let` | `final_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 217 | `src/` | `src/CodegenDispatch.with:7600:13` | `let` | `bp_store_proj` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 218 | `src/` | `src/CodegenDispatch.with:7700:17` | `let` | `gl_mc` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 219 | `src/` | `src/CodegenDispatch.with:7749:13` | `let` | `value_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 220 | `src/` | `src/CodegenDispatch.with:7982:9` | `let` | `st_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 221 | `src/` | `src/CodegenDispatch.with:7995:9` | `let` | `ptr_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 222 | `src/` | `src/CodegenDispatch.with:8925:17` | `let` | `live_enum_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 223 | `src/` | `src/CodegenDispatch.with:8961:13` | `let` | `enum_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 224 | `src/` | `src/CodegenDispatch.with:9061:9` | `let` | `enum_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 225 | `src/` | `src/CodegenDispatch.with:9119:9` | `let` | `fn_val_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 226 | `src/` | `src/CodegenDispatch.with:9120:9` | `let` | `fn_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 227 | `src/` | `src/CodegenDispatch.with:9299:9` | `let` | `owner_idx_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 228 | `src/` | `src/CodegenDispatch.with:9353:9` | `let` | `trait_idx_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 229 | `src/` | `src/CodegenDispatch.with:11240:17` | `let` | `sb_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 230 | `src/` | `src/CodegenDispatch.with:11241:17` | `let` | `sb_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 231 | `src/` | `src/CodegenDispatch.with:11264:13` | `let` | `pc_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 232 | `src/` | `src/CodegenDispatch.with:11265:13` | `let` | `pc_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 233 | `src/` | `src/CodegenDispatch.with:11290:13` | `let` | `ct_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 234 | `src/` | `src/CodegenDispatch.with:11291:13` | `let` | `ct_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 235 | `src/` | `src/CodegenDispatch.with:11321:13` | `let` | `br_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 236 | `src/` | `src/CodegenDispatch.with:11322:13` | `let` | `br_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 237 | `src/` | `src/CodegenDispatch.with:11411:13` | `let` | `dv_vt_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 238 | `src/` | `src/CodegenDispatch.with:12652:25` | `let` | `gc_static_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 239 | `src/` | `src/CodegenDispatch.with:12653:25` | `let` | `gc_static_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 240 | `src/` | `src/CodegenDispatch.with:12794:25` | `let` | `gc_base_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 241 | `src/` | `src/CodegenDispatch.with:12823:29` | `let` | `gc_direct_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 242 | `src/` | `src/CodegenDispatch.with:12824:29` | `let` | `gc_direct_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 243 | `src/` | `src/CodegenDispatch.with:12854:29` | `let` | `gc_direct_fv2` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 244 | `src/` | `src/CodegenDispatch.with:12855:29` | `let` | `gc_direct_ft2` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 245 | `src/` | `src/CodegenDispatch.with:12891:25` | `let` | `gc_de_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 246 | `src/` | `src/CodegenDispatch.with:12922:25` | `let` | `gc_vc_de_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 247 | `src/` | `src/CodegenDispatch.with:12929:29` | `let` | `gc_vc_e_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 248 | `src/` | `src/CodegenDispatch.with:13021:25` | `let` | `gc_fb_fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 249 | `src/` | `src/CodegenDispatch.with:13022:25` | `let` | `gc_fb_ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 250 | `src/` | `src/CodegenDispatch.with:13570:13` | `let` | `dst_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 251 | `src/` | `src/CodegenDispatch.with:13631:17` | `let` | `ab_ret_ptr_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 252 | `src/` | `src/CodegenDispatch.with:13634:21` | `let` | `ab_ret_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 253 | `src/` | `src/CodegenDispatch.with:14226:9` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 254 | `src/` | `src/CodegenDispatch.with:14231:9` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 255 | `src/` | `src/CodegenDispatch.with:14287:9` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 256 | `src/` | `src/CodegenDispatch.with:14292:9` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 257 | `src/` | `src/CodegenDispatch.with:14450:9` | `let` | `enum_sym` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 258 | `src/` | `src/CodegenDispatch.with:14462:17` | `let` | `st` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 259 | `src/` | `src/CodegenDispatch.with:14467:9` | `let` | `st` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 260 | `src/` | `src/CodegenDispatch.with:14500:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 261 | `src/` | `src/CodegenDispatch.with:14562:13` | `let` | `direct_by_id` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 262 | `src/` | `src/CodegenDispatch.with:14566:9` | `let` | `direct` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 263 | `src/` | `src/CodegenDispatch.with:14584:13` | `let` | `direct_by_id` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 264 | `src/` | `src/CodegenDispatch.with:14588:9` | `let` | `direct` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 265 | `src/` | `src/CodegenDispatch.with:14609:13` | `let` | `owner_decl_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 266 | `src/` | `src/CodegenDispatch.with:14820:13` | `let` | `es` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 267 | `src/` | `src/CodegenDispatch.with:14896:13` | `let` | `enum_sym_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 268 | `src/` | `src/CodegenDispatch.with:14914:21` | `let` | `de_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 269 | `src/` | `src/CodegenDispatch.with:15101:9` | `let` | `slot_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 270 | `src/` | `src/CodegenDispatch.with:15107:17` | `let` | `value_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 271 | `src/` | `src/CodegenDispatch.with:15429:13` | `let` | `cl_pm_alloca_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 272 | `src/` | `src/CodegenDispatch.with:15433:17` | `let` | `cl_pm_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 273 | `src/` | `src/CodegenDispatch.with:15918:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 274 | `src/` | `src/CodegenDispatch.with:15958:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 275 | `src/` | `src/CodegenDispatch.with:16012:9` | `let` | `contents` | `Option[&str]` → `Option[str]` | str only |
| 276 | `src/` | `src/CodegenDispatch.with:16026:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 277 | `src/` | `src/CodegenDispatch.with:16033:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 278 | `src/` | `src/CodegenDispatch.with:16051:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 279 | `src/` | `src/CodegenDispatch.with:16082:9` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 280 | `src/` | `src/CodegenDispatch.with:16486:9` | `let` | `actual_ret_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 281 | `src/` | `src/CodegenDispatch.with:16563:9` | `let` | `actual_ret_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 282 | `src/` | `src/CodegenDispatch.with:16662:9` | `let` | `actual_ret_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 283 | `src/` | `src/CodegenDispatch.with:16850:13` | `let` | `cap_alloca_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 284 | `src/` | `src/CodegenDispatch.with:16912:17` | `let` | `src_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 285 | `src/` | `src/CodegenTraits.with:153:13` | `let` | `mapped_idx` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 286 | `src/` | `src/CodegenTraits.with:160:13` | `let` | `decl` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 287 | `src/` | `src/CodegenTraits.with:442:13` | `let` | `tp_count_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 288 | `src/` | `src/CodegenTraits.with:578:13` | `let` | `dtm_m_alloca_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 289 | `src/` | `src/CodegenTraits.with:582:17` | `let` | `dtm_m_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 290 | `src/` | `src/CodegenTraits.with:600:9` | `let` | `trait_idx_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 291 | `src/` | `src/CodegenTraits.with:655:9` | `let` | `trait_idx_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 292 | `src/` | `src/CodegenTraits.with:671:13` | `var` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 293 | `src/` | `src/CodegenTraits.with:672:13` | `var` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 294 | `src/` | `src/CodegenTraits.with:715:9` | `let` | `direct` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 295 | `src/` | `src/CodegenTraits.with:723:9` | `let` | `base_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 296 | `src/` | `src/CodegenTraits.with:729:9` | `let` | `trait_idx_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 297 | `src/` | `src/CodegenTraits.with:746:13` | `let` | `fv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 298 | `src/` | `src/CodegenTraits.with:747:13` | `let` | `ft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 299 | `src/` | `src/CodegenTraits.with:767:9` | `let` | `trait_idx_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 300 | `src/` | `src/CodegenTraits.with:794:17` | `let` | `ofv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 301 | `src/` | `src/CodegenTraits.with:795:17` | `let` | `oft` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 302 | `src/` | `src/CodegenTraits.with:1474:13` | `let` | `rank` | `Option[&isize]` → `Option[isize]` | plain-bits only |
| 303 | `src/` | `src/CodegenTraits.with:1493:13` | `let` | `stored` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 304 | `src/` | `src/CodegenTraits.with:1646:13` | `let` | `fn_val` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 305 | `src/` | `src/CodegenTraits.with:1660:21` | `let` | `gv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 306 | `src/` | `src/CodegenTraits.with:1675:25` | `let` | `elems` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 307 | `src/` | `src/CodegenTraits.with:1677:29` | `let` | `gv` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 308 | `src/` | `src/CodegenTraits.with:2273:13` | `let` | `st_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 309 | `src/` | `src/ComptimeEval.with:2366:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 310 | `src/` | `src/ComptimeEval.with:3628:9` | `let` | `specialization` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 311 | `src/` | `src/ComptimeEval.with:3672:13` | `let` | `resolved_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 312 | `src/` | `src/ComptimeEval.with:3751:17` | `let` | `evaluated_root` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 313 | `src/` | `src/ComptimeEval.with:3765:13` | `let` | `resolved_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 314 | `src/` | `src/ComptimeEval.with:7984:9` | `let` | `recorded` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 315 | `src/` | `src/ComptimeEval.with:7995:13` | `let` | `checked` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 316 | `src/` | `src/InternPool.with:159:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 317 | `src/` | `src/InternPool.with:181:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 318 | `src/` | `src/InternPool.with:199:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 319 | `src/` | `src/InternPool.with:230:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 320 | `src/` | `src/Lsp.with:491:13` | `let` | `tid_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 321 | `src/` | `src/Lsp.with:519:17` | `let` | `trait_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 322 | `src/` | `src/Lsp.with:543:9` | `let` | `opt` | `Option[&str]` → `Option[str]` | str only |
| 323 | `src/` | `src/MirCore.with:530:9` | `let` | `body_idx` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 324 | `src/` | `src/MirCore.with:4061:5` | `let` | `repr` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 325 | `src/` | `src/MirCore.with:4324:5` | `let` | `class` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 326 | `src/` | `src/MirLower.with:3690:9` | `let` | `entry_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 327 | `src/` | `src/MirLower.with:8606:9` | `let` | `recorded_mono` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 328 | `src/` | `src/MirLower.with:8609:9` | `let` | `recorded_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 329 | `src/` | `src/MirLower.with:9690:9` | `let` | `recorded_mono` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 330 | `src/` | `src/MirLower.with:9693:9` | `let` | `recorded_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 331 | `src/` | `src/MirLower.with:11777:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 332 | `src/` | `src/MirLower.with:12753:9` | `let` | `recorded_mono` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 333 | `src/` | `src/MirLower.with:12883:9` | `let` | `bc_resolved` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 334 | `src/` | `src/MirLower.with:14515:9` | `let` | `recorded_method_sig_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 335 | `src/` | `src/MirLower.with:14680:9` | `let` | `pipeline_ret` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 336 | `src/` | `src/MirLower.with:15743:9` | `let` | `clone_fn_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 337 | `src/` | `src/MirLower.with:15744:9` | `let` | `clone_sig_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 338 | `src/` | `src/MirLower.with:15745:9` | `let` | `clone_mono_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 339 | `src/` | `src/MirLower.with:16739:9` | `let` | `recorded_sig_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 340 | `src/` | `src/MirLower.with:18019:17` | `let` | `gc_selected` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 341 | `src/` | `src/MirLower.with:18472:13` | `let` | `selected_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 342 | `src/` | `src/Resolve.with:509:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 343 | `src/` | `src/Resolve.with:1271:13` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 344 | `src/` | `src/Resolve.with:2161:17` | `let` | `cached_idx` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 345 | `src/` | `src/Sema.with:3144:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 346 | `src/` | `src/Sema.with:3155:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 347 | `src/` | `src/Sema.with:5576:9` | `let` | `flat_path` | `Option[&str]` → `Option[str]` | str only |
| 348 | `src/` | `src/Sema.with:5646:9` | `let` | `cur` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 349 | `src/` | `src/Sema.with:5647:9` | `let` | `target` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 350 | `src/` | `src/Sema.with:5903:9` | `let` | `cur` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 351 | `src/` | `src/Sema.with:5904:9` | `let` | `target` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 352 | `src/` | `src/Sema.with:5935:9` | `let` | `cur` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 353 | `src/` | `src/Sema.with:5936:9` | `let` | `target` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 354 | `src/` | `src/Sema.with:5953:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 355 | `src/` | `src/Sema.with:6186:9` | `let` | `record` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 356 | `src/` | `src/Sema.with:9295:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 357 | `src/` | `src/Sema.with:9399:9` | `let` | `iface` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 358 | `src/` | `src/Sema.with:11550:9` | `let` | `fty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 359 | `src/` | `src/Sema.with:11681:9` | `let` | `direct` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 360 | `src/` | `src/Sema.with:11684:9` | `let` | `specialization` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 361 | `src/` | `src/Sema.with:11970:9` | `let` | `declaring` | `Option[&str]` → `Option[str]` | str only |
| 362 | `src/` | `src/Sema.with:11980:17` | `let` | `own` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 363 | `src/` | `src/Sema.with:11995:9` | `let` | `own` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 364 | `src/` | `src/Sema.with:12001:13` | `let` | `declaring` | `Option[&str]` → `Option[str]` | str only |
| 365 | `src/` | `src/Sema.with:12006:13` | `let` | `declaring` | `Option[&str]` → `Option[str]` | str only |
| 366 | `src/` | `src/Sema.with:12112:9` | `let` | `prior` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 367 | `src/` | `src/SemaCheck.with:2481:17` | `let` | `o_entry` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 368 | `src/` | `src/SemaCheck.with:4208:9` | `let` | `start_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 369 | `src/` | `src/SemaCheck.with:4238:9` | `let` | `specialization` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 370 | `src/` | `src/SemaCheck.with:4370:9` | `let` | `known` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 371 | `src/` | `src/SemaCheck.with:4494:9` | `let` | `cur_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 372 | `src/` | `src/SemaCheck.with:4507:9` | `let` | `start_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 373 | `src/` | `src/SemaCheck.with:5303:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 374 | `src/` | `src/SemaCheck.with:6521:13` | `let` | `prior` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 375 | `src/` | `src/SemaCheck.with:8622:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 376 | `src/` | `src/SemaCheck.with:11385:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 377 | `src/` | `src/SemaCheck.with:12001:13` | `let` | `global_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 378 | `src/` | `src/SemaCheck.with:18332:9` | `let` | `v_fty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 379 | `src/` | `src/SemaCheck.with:18421:17` | `let` | `impl_ty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 380 | `src/` | `src/SemaCheck.with:18448:17` | `let` | `recv_ty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 381 | `src/` | `src/SemaCheck.with:18556:9` | `let` | `local` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 382 | `src/` | `src/SemaCheck.with:18838:9` | `let` | `in_body` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 383 | `src/` | `src/SemaCheck.with:18846:9` | `let` | `at` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 384 | `src/` | `src/SemaCheck.with:22231:9` | `let` | `saved_ty` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 385 | `src/` | `src/SemaCheck.with:22234:9` | `let` | `saved_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 386 | `src/` | `src/SemaCheck.with:22237:9` | `let` | `saved_mono` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 387 | `src/` | `src/SemaCheck.with:22252:9` | `let` | `new_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 388 | `src/` | `src/SemaCheck.with:22257:9` | `let` | `new_mono` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 389 | `src/` | `src/SemaCheck.with:25182:13` | `let` | `self_bound` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 390 | `src/` | `src/SemaCheck.with:27258:9` | `let` | `start` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 391 | `src/` | `src/SemaCheck.with:29719:9` | `let` | `resolved_sig` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 392 | `src/` | `src/SemaCheck.with:30896:9` | `let` | `cur_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 393 | `src/` | `src/SemaCheck.with:33890:9` | `let` | `candidate_count` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 394 | `src/` | `src/SemaCheck.with:34328:13` | `let` | `contents` | `Option[&str]` → `Option[str]` | str only |
| 395 | `src/` | `src/SemaCheck.with:34397:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 396 | `src/` | `src/SemaCheck.with:35016:9` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 397 | `src/` | `src/SemaCheck.with:37230:13` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 398 | `src/` | `src/SemaCheck.with:43227:21` | `let` | `inner_ty` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 399 | `src/` | `src/SemaCheck.with:43281:13` | `let` | `carrier` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 400 | `src/` | `src/SemaCheck.with:43428:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 401 | `src/` | `src/SemaCheck.with:43495:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 402 | `src/` | `src/SemaCheck.with:43511:13` | `let` | `carrier` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 403 | `src/` | `src/SemaCheck.with:43558:13` | `let` | `cached_base_ty` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 404 | `src/` | `src/SemaCheck.with:43591:17` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 405 | `src/` | `src/SemaCheck.with:44109:9` | `let` | `base_ty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 406 | `src/` | `src/SemaCheck.with:44226:9` | `let` | `fty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 407 | `src/` | `src/SemaCheck.with:44306:9` | `let` | `fty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 408 | `src/` | `src/SemaCheck.with:44396:13` | `let` | `field_ty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 409 | `src/` | `src/SemaCheck.with:44495:9` | `let` | `global_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 410 | `src/` | `src/SemaCheck.with:44572:9` | `let` | `field_ty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 411 | `src/` | `src/SemaCheck.with:44635:9` | `let` | `cached` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 412 | `src/` | `src/SemaCheck.with:45094:9` | `let` | `recv_ty_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 413 | `src/` | `src/SemaCheck.with:45575:9` | `let` | `opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 414 | `src/` | `src/SemaDecl.with:152:13` | `let` | `identity` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 415 | `src/` | `src/SemaDecl.with:758:17` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 416 | `src/` | `src/SemaDecl.with:898:17` | `let` | `repr_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 417 | `src/` | `src/compiler/BundleInterfaceEmit.with:661:9` | `let` | `tid_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 418 | `src/` | `src/compiler/BundleInterfaceEmit.with:687:13` | `let` | `rebound_at` | `Option[&str]` → `Option[str]` | str only |
| 419 | `src/` | `src/compiler/BundleInterfaces.with:463:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 420 | `src/` | `src/compiler/BundleInterfaces.with:598:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 421 | `src/` | `src/compiler/BundleInterfaces.with:636:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 422 | `src/` | `src/compiler/foundation/SourceMap.with:26:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 423 | `src/` | `src/compiler/foundation/SourceMap.with:37:9` | `let` | `existing` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 424 | `test/ (other)` | `test/behavior/behav_1810_str_range_returned.with:31:5` | `let_destr` | `a,b` | `(&str, &str)` → `(str, str)` | str only |
| 425 | `test/ (other)` | `test/behavior/behav_1810_str_view_aggregates.with:27:5` | `let` | `t` | `(&str, isize)` → `(str, isize)` | str only |
| 426 | `test/ (other)` | `test/behavior/behav_1810_str_view_aggregates.with:31:5` | `let_destr` | `a,b` | `(&str, &str)` → `(str, str)` | str only |
| 427 | `test/ (other)` | `test/behavior/behav_1810_str_view_params.with:80:5` | `let` | `t` | `(&str, isize)` → `(str, isize)` | str only |
| 428 | `test/ (other)` | `test/behavior/behav_1903b_from_static_union_qualified_ok.with:30:5` | `let_destr` | `p,q` | `(&i32, &i32)` → `(i32, i32)` | plain-bits only |
| 429 | `test/ (other)` | `test/behavior/behav_a2_unchanged_type_pins.with:42:5` | `let` | `f0` | `Option[&str]` → `Option[str]` | str only |
| 430 | `test/ (other)` | `test/behavior/behav_a2_unchanged_type_pins.with:43:5` | `let` | `l0` | `Option[&str]` → `Option[str]` | str only |
| 431 | `test/ (other)` | `test/behavior/behav_a2_unchanged_type_pins.with:51:5` | `let` | `found` | `Option[&str]` → `Option[str]` | str only |
| 432 | `test/ (other)` | `test/behavior/behav_btree_engine.with:31:5` | `let_destr` | `fk,fv` | `(&i32, &str)` → `(i32, str)` | mixed (plain-bits + str) |
| 433 | `test/ (other)` | `test/behavior/behav_btree_engine.with:33:5` | `let_destr` | `lk,lv` | `(&i32, &str)` → `(i32, str)` | mixed (plain-bits + str) |
| 434 | `test/ (other)` | `test/behavior/behav_btree_word_keys.with:31:5` | `let_destr` | `fk` | `(&i64, &str)` → `(i64, str)` | mixed (plain-bits + str) |
| 435 | `test/ (other)` | `test/behavior/behav_btree_word_keys.with:32:5` | `let_destr` | `lk` | `(&i64, &str)` → `(i64, str)` | mixed (plain-bits + str) |
| 436 | `test/ (other)` | `test/behavior/behav_btree_word_keys.with:66:5` | `let_destr` | `first` | `(&u16, &i32)` → `(u16, i32)` | plain-bits only |
| 437 | `test/ (other)` | `test/behavior/behav_d139_bare_fn_48_matrix.with:135:5` | `let` | `found_pipe` | `Option[&str]` → `Option[str]` | str only |
| 438 | `test/ (other)` | `test/behavior/behav_d22_discenum_bare_none_collision.with:34:9` | `let` | `ptr_ty_opt` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 439 | `test/ (other)` | `test/behavior/behav_d22_exact_carrier_contextual_copy.with:67:5` | `let` | `forwarded` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 440 | `test/ (other)` | `test/behavior/behav_d22_nll_condition_then_copy.with:15:9` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 441 | `test/ (other)` | `test/behavior/behav_d22_unwrap_owned_return_positions.with:13:5` | `let` | `o` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 442 | `test/ (other)` | `test/behavior/behav_d22_view_join_literal_width.with:11:5` | `let` | `raw` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 443 | `test/ (other)` | `test/behavior/behav_d22_view_join_literal_width.with:12:5` | `let` | `missing` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 444 | `test/ (other)` | `test/behavior/behav_distinct_compat.with:71:5` | `let` | `val` | `Option[&str]` → `Option[str]` | str only |
| 445 | `test/ (other)` | `test/behavior/behav_hashmap.with:11:5` | `let` | `v1` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 446 | `test/ (other)` | `test/behavior/behav_hashmap.with:13:5` | `let` | `v2` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 447 | `test/ (other)` | `test/behavior/behav_hashmap.with:19:5` | `let` | `v1` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 448 | `test/ (other)` | `test/behavior/behav_hashmap.with:22:5` | `let` | `v2` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 449 | `test/ (other)` | `test/behavior/behav_hashmap.with:28:5` | `let` | `v` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 450 | `test/ (other)` | `test/behavior/behav_iter_pipeline_local.with:12:9` | `let` | `item` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 451 | `test/ (other)` | `test/behavior/behav_ordered_map.with:26:5` | `let_destr` | `fk,fv` | `(&i32, &str)` → `(i32, str)` | mixed (plain-bits + str) |
| 452 | `test/ (other)` | `test/behavior/behav_ordered_map.with:28:5` | `let_destr` | `lk,lv` | `(&i32, &str)` → `(i32, str)` | mixed (plain-bits + str) |
| 453 | `test/ (other)` | `test/behavior/behav_veciter_generic.with:15:9` | `let` | `item` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 454 | `test/ (other)` | `test/behavior/behav_veciter_generic.with:31:9` | `let` | `w` | `Option[&str]` → `Option[str]` | str only |
| 455 | `test/ (other)` | `test/behavior/behav_veciter_iter_trait.with:27:9` | `let` | `item` | `Option[&str]` → `Option[str]` | str only |
| 456 | `test/ (other)` | `test/behavior/issue59_method_query_dump_mir.with:20:9` | `let` | `maybe` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 457 | `test/ (other)` | `test/behavior/issue737_generic_ref_param_autoref.with:13:9` | `let` | `nx` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 458 | `test/ (other)` | `test/behavior/lib/issue59_queries/builtins.with:19:9` | `let` | `maybe` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 459 | `test/ (other)` | `test/behavior/lib/issue59_queries/methods.with:12:9` | `let` | `maybe` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 460 | `test/ (other)` | `test/behavior/lib/issue61_queries/builtins.with:19:9` | `let` | `maybe` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 461 | `test/ (other)` | `test/codegen/codegen_hashmap_ops.with:8:5` | `let` | `val` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 462 | `test/compile_errors/` | `test/compile_errors/err_1903b_tuple_view_write_while_live.with:14:5` | `let_destr` | `p,q` | `(&i32, &i32)` → `(i32, i32)` | plain-bits only |
| 463 | `test/compile_errors/` | `test/compile_errors/err_1903b_union_tuple_global_omitted.with:14:5` | `let_destr` | `p,q` | `(&i32, &i32)` → `(i32, i32)` | plain-bits only |
| 464 | `test/compile_errors/` | `test/compile_errors/err_3483_wave13_match_move_view_origin.with:12:5` | `let` | `carried` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 465 | `test/compile_errors/` | `test/compile_errors/err_999_suspend_guard_through_tuple.with:18:5` | `let` | `pair` | `(&i32, isize)` → `(i32, isize)` | plain-bits only |
| 466 | `test/compile_errors/` | `test/compile_errors/err_a2_unannotated_first_stays_view.with:8:5` | `let` | `x` | `Option[&str]` → `Option[str]` | str only |
| 467 | `test/compile_errors/` | `test/compile_errors/err_d22_nested_pattern_origin_after_clear.with:14:5` | `let_else` | `left,right` | `Option[&(i32, i32)]` → `Option[(i32, i32)]` | plain-bits only |
| 468 | `test/compile_errors/` | `test/compile_errors/err_d22_ordered_map_first_origin_after_mutation.with:9:5` | `let_destr` | `k,view` | `(&i32, &i32)` → `(i32, i32)` | plain-bits only |
| 469 | `test/compile_errors/` | `test/compile_errors/err_d22_origin_additional_reference_layer.with:15:5` | `let` | `pair` | `(isize, &isize)` → `(isize, isize)` | plain-bits only |
| 470 | `test/compile_errors/` | `test/compile_errors/err_d22_origin_option_combinator_after_clear.with:14:5` | `let` | `carried` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 471 | `test/compile_errors/` | `test/compile_errors/err_d22_origin_pattern_after_clear.with:15:5` | `let_else` | `view` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 472 | `test/compile_errors/` | `test/compile_errors/err_d22_tuple_origin_after_clear.with:14:5` | `let` | `carrier` | `(&i32, bool)` → `(i32, bool)` | plain-bits only |
| 473 | `test/compile_errors/` | `test/compile_errors/err_d22_tuple_origin_after_clear.with:15:5` | `let_destr` | `view` | `(&i32, bool)` → `(i32, bool)` | plain-bits only |
| 474 | `test/compile_errors/` | `test/compile_errors/err_element_view_option_carrier_mutated.with:13:5` | `let` | `o` | `Option[&str]` → `Option[str]` | str only |
| 475 | `test/compile_errors/` | `test/compile_errors/err_element_view_tuple_carrier_mutated.with:14:5` | `let` | `t` | `(&str, &str)` → `(str, str)` | str only |
| 476 | `test/compile_errors/` | `test/compile_errors/err_option_view_fn_declared_after_caller.with:7:5` | `let` | `r` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 477 | `test/compile_errors/` | `test/compile_errors/err_variant_shorthand_payload_checked.with:9:5` | `let` | `_` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 478 | `test/ (other)` | `test/comptime_diff/cd_map.with:30:9` | `let` | `v` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 479 | `test/ (other)` | `test/d_acceptance/behav_d22_view_join_literal_width.with:10:5` | `let` | `raw` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 480 | `test/ (other)` | `test/d_acceptance/behav_d22_view_join_literal_width.with:11:5` | `let` | `missing` | `Option[&i64]` → `Option[i64]` | plain-bits only |
| 481 | `test/ (other)` | `test/d_acceptance/behav_distinct_compat.with:70:5` | `let` | `val` | `Option[&str]` → `Option[str]` | str only |
| 482 | `test/ (other)` | `test/d_acceptance/behav_hashmap.with:10:5` | `let` | `v1` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 483 | `test/ (other)` | `test/d_acceptance/behav_hashmap.with:12:5` | `let` | `v2` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 484 | `test/ (other)` | `test/d_acceptance/behav_hashmap.with:18:5` | `let` | `v1` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 485 | `test/ (other)` | `test/d_acceptance/behav_hashmap.with:21:5` | `let` | `v2` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 486 | `test/ (other)` | `test/d_acceptance/behav_hashmap.with:27:5` | `let` | `v` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 487 | `test/ (other)` | `test/d_acceptance/behav_veciter_generic.with:14:9` | `let` | `item` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 488 | `test/ (other)` | `test/d_acceptance/behav_veciter_generic.with:30:9` | `let` | `w` | `Option[&str]` → `Option[str]` | str only |
| 489 | `test/ (other)` | `test/d_acceptance/behav_veciter_iter_trait.with:26:9` | `let` | `item` | `Option[&str]` → `Option[str]` | str only |
| 490 | `test/ (other)` | `test/d_acceptance/issue59_method_query_dump_mir.with:19:9` | `let` | `maybe` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 491 | `test/ (other)` | `test/debug_alloc/da_2019_cancel_inside_lazy_adapter_chain.with:84:5` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 492 | `test/ (other)` | `test/debug_alloc/da_enum_display_payload_parts.with:59:9` | `let` | `g` | `Option[&str]` → `Option[str]` | str only |
| 493 | `test/ (other)` | `test/debug_alloc/da_join_element_view.with:15:5` | `let` | `t` | `(&str, &str)` → `(str, str)` | str only |
| 494 | `test/ (other)` | `test/debug_alloc/da_join_element_view.with:16:5` | `let` | `o` | `Option[&str]` → `Option[str]` | str only |
| 495 | `test/ (other)` | `test/emit_c/map_get_option_view.with:6:5` | `let` | `cur_opt` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 496 | `test/ (other)` | `test/emit_c/option_nullable_pointer.with:43:5` | `let` | `got` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 497 | `test/ (other)` | `test/phase/dump_typed_d22_contextual_copy.with:86:5` | `let` | `forwarded` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 498 | `test/ (other)` | `test/spec/spec_ss03_4_returning_references.with:33:5` | `let` | `r` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 499 | `test/ (other)` | `test/spec/spec_ss03_4_returning_references.with:40:5` | `let` | `r` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 500 | `test/ (other)` | `test/spec/spec_ss13_2_hashmap_lookup_borrowing.with:22:5` | `let` | `found` | `Option[&i32]` → `Option[i32]` | plain-bits only |
| 501 | `test/ (other)` | `test/wasm/wasm_alloc.with:23:5` | `let` | `two` | `Option[&i32]` → `Option[i32]` | plain-bits only |

## Edge-Case Observations (Not in Carrier Count Above)

- `EDGE_REF_CARRIER	test/spec/spec_ss13_3_collection_operations.with:97:5	let_destr	n0,s0	&(i32, str) -> (i32, str)	exp=0	gdepth=0`
- `EDGE_REF_CARRIER	test/spec/spec_ss13_3_collection_operations.with:98:5	let_destr	n1,s1	&(i32, str) -> (i32, str)	exp=0	gdepth=0`
- `LET_ELSE_BARE_REF	test/spec/spec_ss13_3_collection_operations.with:179:5	let_destr	i0,v0	&(i64, i32) -> (i64, i32)	exp=0	gdepth=0`
- `LET_ELSE_BARE_REF	test/spec/spec_ss13_3_collection_operations.with:180:5	let_destr	i2,v2	&(i64, i32) -> (i64, i32)	exp=0	gdepth=0`
- `EDGE_REF_CARRIER	test/compile_errors/err_d22_origin_additional_reference_layer.with:17:5	let_destr	nested	&(isize, &isize) -> (isize, isize)	exp=0	gdepth=0`
- `LET_ELSE_BARE_REF	test/behavior/behav_d260_binding_named_like_member.with:49:9	let_destr	repr	&R -> R	exp=0	gdepth=0`
- `LET_ELSE_BARE_REF	test/behavior/behav_1994_tuple_holds_unit.with:25:5	let_destr	n	&(i64, Unit) -> (i64, Unit)	exp=0	gdepth=0`
