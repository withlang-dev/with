# v0.17 — The first fifteen minutes

The first program a visitor sees on the With homepage is theirs to change. They can run it, break it, follow a compiler diagnostic, fix it and take the edited source home. **Installation comes after the first success.**

The goal is for someone meeting With for the first time to discover what makes it different by accomplishing something useful. The first fifteen minutes start when the page opens. They include download time, mistakes and any time spent looking for instructions.

## The first screen

The homepage opens with **With is the ultimate luxury programming language.** Immediately below it is a working editor. The source is readable and selectable as soon as the page arrives. The editor starts with the complete FizzBuzz example.

```with
for i in 1..=100:
    match (i % 3, i % 5):
        (0, 0) => "FizzBuzz"
        (0, _) => "Fizz"
        (_, 0) => "Buzz"
        _      => f"{i}"
    |> print
```

The first invitation is **Change 5 to 7. What happens to 15 and 21?** Run shows the answer alongside the code. The result changes from `FizzBuzz` to `Fizz` on line 15 and from `Fizz` to `FizzBuzz` on line 21. The visitor can see both lines together. The complete output remains available.

The caption invites the visitor to follow the indentation from `|> print` to `match`. One print handles all four answers. Editing and syntax highlighting work while the compiler loads.

The repository README opens with the same runnable example, a link directly to its editor and a short route to installation. The source is readable on GitHub. The release version, platform downloads, health checks and contributor material remain easy to find under their own headings.

## A task worth taking home

The next example answers a question someone might actually have at work. **Which requests took at least a quarter of a second?** A small data set travels with the example. The visitor can change the threshold, add a measurement and see the result.

```with
// %%
let times = [72, 310, 96, 850]
let limit = 250

// %%
for ms in times:
    if ms >= limit: print(ms)
```

Run prints `310` and `850` on separate lines. Changing the limit to `500` leaves `850`. Adding a measurement of exactly `500` reveals the boundary condition. The visitor can switch the last line between the three block forms, edit any of them and run again.

```with
if ms >= limit: print(ms)

if ms >= limit:
    print(ms)

if ms >= limit { print(ms) }
```

The three choices replace the same conditional inside the loop. The editor previews the change, preserves surrounding code and offers Undo. A visitor who has edited the conditional can see the alternatives for the original example separately. Selecting an alternative always requires an explicit edit.

**Download source** saves the current buffer as `slow.with`, including the visitor's changes and cell markers. **Run on my machine** shows the installer for the selected platform and the command to run from the download directory.

```text
with run slow.with
```

The command runs the edited report as a native program. The visitor can keep working in an ordinary editor. The cell markers are comments in the script.

## The browser experience

| Location | Behaviour |
|---|---|
| Above the editor | The example title, a short question, an example chooser and the With release in use. Each shipped example has a direct URL. |
| Editor | Ordinary editable With source, line numbers, diagnostic underlines, selection and keyboard access. The primary action is **Run**. While running it becomes **Stop**. |
| Result | Output beside the source on wide screens and below it on narrow screens. A status line distinguishes loading, compiling, running, completion, cancellation and failure. |
| Diagnostics | Selecting a diagnostic takes the visitor to the offending range. Related locations link back to earlier declarations or uses. |
| Below the editor | **Reset**, **Download source** and **Run on my machine**. Reset restores the published example and supports Undo. Switching examples preserves each draft for the life of the page. |

The visitor can press Ctrl+Enter or Command+Enter to run. Keyboard focus stays at the edit. A screen reader announces completion and the number of errors. The output is selectable plain text. At 320 CSS pixels and at 200% zoom, controls remain reachable and horizontal scrolling stays inside code and output.

Run captures a revision. A subsequent edit marks the displayed result as belonging to an earlier revision. A late reply can update only its own revision. The next Run supersedes outstanding work. Stop preserves the source and any partial output, labelled as interrupted. A failed download offers Retry and keeps the editor, source download and local instructions usable.

## Running an edit

The page loads source and controls first. Run during loading queues the selected revision and displays progress. A visible **Ready offline** state means that the compiler and all inputs for the selected example are available on this device. Compilation and execution use the current buffer locally. Following a link opens a published example. The visitor decides when to run it.

Each Run starts fresh. A failed check preserves the source, highlights the relevant range and makes the next edit easy. A program requesting a native facility gets a diagnostic and instructions for running locally.

## Installation and discovery

The installation page offers macOS, Linux and Windows explicitly, suggests the current platform, shows the release and architecture, and offers the published installer and a direct download with verification instructions. The first check runs the visitor's own file. A visitor starting from the terminal can download the original example alongside the instructions.

The page covers a fresh shell that cannot find `with`, a different installed release and a file saved under another name. It shows how to locate the executable and the downloaded source, then returns to the interrupted step. Platform-specific instructions are tested from a clean account.

After the report works, the next choices are phrased as tasks. **Query my data**, **Draw something**, **Use a C library** and **Step back through a program** each open a working example or a verified local walkthrough. Someone arriving with a specific goal can go straight there.

## How we know it works

**Automated release evidence.** Drive the published page in Chromium, Firefox and WebKit. Exercise a cold visit, cached visit, offline edit, compile error, recovery, Stop during compilation and execution, a stale result, Reset, keyboard navigation and download. Check that an edited program and its inputs stay local. Run the downloaded bytes on each supported native platform. Compare the report from the page and the downloaded script. Publish cold and warm measurements with the browser, device and network conditions.

**First-time use.** Give programmers who have never used With the homepage address and a task. Ask them to find requests of at least 500 ms in a supplied sample, add a boundary case and take the working program away. Leave the choice of tools and route to them. Allow the public materials and keep the author out of the session.

Record the time to first edit, first successful run, correct result and saved program. Ask what they discovered and have them demonstrate it. The target is a correct, reusable program and three independently discovered conveniences within fifteen minutes. Record what each person actually found, each intervention and each point of confusion. A scripted tour completion measures whether the route works. The independent exercise measures whether people can find it.

Repeat the exercise after addressing the observed friction. Include people coming from scripting and systems languages. Report the number who completed each step, including those who stopped. Keep participant code and observations private unless they agree to publication.
