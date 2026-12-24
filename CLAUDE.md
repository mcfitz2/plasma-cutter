# Working on this project

A fold-away CNC plasma cutter, at the design stage: nothing is built. Start with [docs/handoff.md](docs/handoff.md) for the current state and next steps, and [docs/design-doc.md](docs/design-doc.md) for the design itself.

## Always show screenshots

**Whenever a significant piece of work is complete, show the user screenshots of the result, without being asked.** The work isn't finished until they have seen it.

- **What counts:** a new or changed CAD part or assembly, a board layout or schematic change, a new enclosure or fit check, a page or screen, a chart, a simulation result. Skip it for text-only edits, small fixes and changes with nothing to look at.
- **What to show:** the finished thing from an angle that shows what changed. For something enclosed, show it closed and open. For a board, show the 3D view or both copper layers. For a change, show before and after if it helps.
- **Look first:** open each picture yourself and check it for mistakes before showing it.
- **How:** save them in `screenshots/` (ignored by git) with clear names. Show them in the chat if the app can; otherwise run `open` on the files. Say in one line what each one shows.
- **If a screenshot can't be taken,** say so and why. Don't skip it silently.
- Put a picture in `docs/images/` only if a document uses it.

## Safety rules for the design

- Half of the cutter board sits at arc voltage, up to about 300 V. Keep at least 6 mm of bare board between the two sides. Only U2 and U3 may cross.
- Never suggest plugging USB into the Pico while the plasma cutter is powered.
- The arc voltage never enters the electronics enclosure or the Cat5 cable.
- The E-stop must open the torch trigger directly, not through software.
- Never weaken a check in `pcb/` to make it pass. Fix the board, or ask.

## How the user likes to work

- Lead with the answer, in plain language and short. Say plainly when something is unverified, estimated or wrong.
- **Save in Fusion after every major change.** A crash once lost an unsaved model.
- Don't overbuild. Size parts to their real loads, and use fewer parts.
- Parts, in order of preference: already on hand, off the shelf, 3D printed, flat laser cut, bent. No machine tools are available, so nothing may need a mill or lathe.
- Use real manufacturer or McMaster-Carr models, with the part number in the component name.
- Machine screws up to 5 mm are metric; larger hardware is imperial. Use heat-set inserts in printed parts, not captive nuts.
- Prints are PLA or ASA on a Bambu Lab P1S with a 0.6 mm nozzle, without supports. No teardrop holes. Use the largest fillet that works.
- Boards: KiCad, built for JLCPCB's lowest cost. Avoid "extended" parts with a loading fee, and hand-solder where that is cheaper.

## This repository

- It is public. Never commit Wi-Fi details, addresses, order details or controller settings dumps.
- Run the matching checks before pushing: `pcb/` and `firmware/` each have their own, and GitHub runs both.
- When the design changes, update the design doc in the same piece of work.
- Write documents in plain words, with short sentences.
