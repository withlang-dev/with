# The desktop application package

After v0.17 (Eric, 2026-12-10). This was the "Desktop application" part of
the v0.17 plan (`017-plan.md`), moved here unchanged apart from this note.
It is a plan, not a specification.

## What the package covers

The With UI framework is its own track, so the desktop package covers what every desktop program needs regardless of UI:

- **Bundling and signing hooks:** macOS `.app` with `Info.plist` and icon, signed and notarized with the developer's own identity; Windows icon, manifest and version resource; Linux `.desktop` file and AppImage.
- **Native services:** open and save dialogs, message boxes, clipboard, notifications, through facades over each platform's API.
- **UI for tools:** Dear ImGui through its C binding (cimgui) as a facade, which pairs with raylib and is what game developers already use for editors and debug tools.

## Open question

**Desktop UI.** Dear ImGui through a cimgui facade for tool UIs, leaving the
With UI framework (`future-with-ui.md`) on its own track. The v0.17 plan
recommended ImGui; it was not decided.
