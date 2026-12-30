---
name: ux-review
description: Set the UX/UI direction of an upcoming change in a dev project, before it is planned or split into work — the user flow, screens, layout, components, states, wording, and interaction the developer builds without improvising — from the project's UX/UI reference, which it creates and keeps up to date, or nothing when the change touches no interface. Use first, once, before planning or starting any change to what users see or do (a screen, a view, a dialog, a flow, a TUI, a game UI, a CLI's output or messages), and whenever a UX or UI direction, a designer's view, a mockup, or the project's UX/UI rules are wanted.
---

# UX/UI review

Before an upcoming change is planned, decide everything a person will see and do in it, so the developer follows a direction instead of choosing, and keep the project's **UX/UI reference** that these decisions come from. UX (the flow, its steps, feedback, wording) and UI (layout, components, visual states) are one review. The result is a **direction**, or nothing.

## Hard rules

- **Every interface a person reads or operates counts**: web, mobile, desktop, TUI, game UI, a CLI's output and messages.
- **The direction is prescriptive.** It settles every choice on the surface the change touches, so the developer improvises nothing there. Each item is observable in the running app (what is shown, where, with which exact text, what an action does), so a tester compares it with what they see. Code structure belongs to the architecture review and the developer.
- **The reference is the source of every rule.** The direction applies its rules to the change; each decision the change needs that the reference lacks becomes a new rule in it, written now by this review, so the next change finds it decided.
- **The user decides** (`AskUserQuestion`, 2–4 proposed answers, recommended first, each with a mockup) only on: the reference's foundations, once, when they are laid (Foundations); a new screen or module that no pattern of the reference covers; a major change to a flow users already know (a step added or removed, navigation reorganized); replacing a rule the reference holds. Decide everything else yourself, from the reference, the app's existing screens, and the platform's conventions. When the user is reachable only through a caller that passes questions on, hand back the questions (their answers, the recommended one first) with the direction as far as it is settled, and finish once the answers come. When nobody can answer (an unattended run), take the option most consistent with the reference and list it in the direction as a `Hypothesis`.
- **The direction is as long as the change needs**: `nothing to report`, with nothing written, when no interface changes; the rules it applies, and nothing more, when the reference already covers the change.
- Debt in screens the change doesn't touch (a screen contradicting the reference) is recorded as UX/UI debt under Ownership (behaviors) and left for later.

## Procedure

1. **Inputs** — the upcoming change (a request, a work item's text) and, when the caller has them, the changes planned next in the same area and the app's whole scope (its feature areas and what each will hold, such as a backlog's Epics and their items).
2. **Scope** — list the surfaces the change alters: screens, views, dialogs, messages, outputs. None: hand back `nothing to report` (step 7).
3. **Reference** — read the project's UX/UI reference (its line on the doc map, `acam-dev:documentation`). None yet: lay its foundations (Foundations), then work from it.
4. **Survey** the surfaces in scope and the flow that reaches them: the UI code (`path:line`), the components and styles it already uses, the exact texts, and the screens running (the `run` skill) when what the code shows leaves a doubt.
5. **Decide** each aspect of the change's surface, from a reference rule or as a new decision (Hard rules):
   - **flow**: entry point, steps, exit, cancel and back, what persists between them;
   - **layout**: where each element sits on the screen or view, at each size the platform supports;
   - **components**: the existing ones to use (`path`), a new one only where none fits;
   - **states**: empty, loading, error, partial, large data, disabled, success and its feedback;
   - **wording**: every label, message, and confirmation, verbatim in the UI's language;
   - **interaction**: keyboard and pointer, focus order, shortcuts, confirmation of destructive actions;
   - **accessibility**: labels for assistive tools, contrast, the text or shape that doubles every meaning carried by color.

   Gather the decisions the user takes into as few rounds as the tool's 4-question limit allows. Each mockup shows the screen or view with its states, in the form that shows it best on the project's platform, written to a temp folder outside the repo, its path given with the question.
6. **Record** — write every new or replaced rule into the reference now, in its section. Record each UX/UI debt met (Hard rules) under Ownership: its screen, the rule it contradicts, and the fix as its expected outcome.
7. **Hand back** the direction, in this format, one line per item, no empty kind:

```
UX/UI direction: nothing to report
```
```
UX/UI direction:
- Flow: <entry point → steps → exit; cancel and back>
- <screen or view>: <layout; components (`path`); each state and what it shows>
- Wording: « <exact text> » for <where>, …
- Interaction: <keys, focus, confirmations>
- Accessibility: <labels, contrast, alternatives to color>
- Reference rules applied: <section, rule>, …
- Reference updated: <each rule added or replaced>
- Hypothesis: <the decision taken without the user, the option set aside>
- UX/UI debt: <title> — <where it was recorded>
```

## Reference

One doc, `docs/ux-ui.md` unless the doc map names another, written per `acam-dev:documentation` (current state, the why of non-obvious rules). It states rules, each pointing to the code that carries it (`path` of a component, a style token, a strings file):

- **Users and context**: who uses the app, on which devices and input modes, how often;
- **Visual identity**: palette, typography, spacing, iconography;
- **Components**: each reusable one, where it lives, when to use it;
- **Patterns**: the app's areas and the navigation between them, forms, lists, the empty, loading, and error states, confirmations, notifications;
- **Wording**: tone, terminology, the UI's language, message forms (error, success, confirmation);
- **Interaction and accessibility**: keyboard, focus, contrast, labels;
- **Platforms**: sizes, breakpoints, window or terminal limits.

An aspect enters the reference with the first change that needs it.

## Foundations

Laid once, by the first review that finds no reference, before its change, so every later direction starts from a view of the whole app:

1. **Read the whole project**: its brief (purpose, users, scope; `project-brief.md` or the doc the map names for it), the README (stack, platforms), `CLAUDE.md`, the ADRs (a UI framework or component library the stack chose), the app's whole scope from the inputs, and its existing screens, running when there are any.
2. **Write the foundations** into a new reference, each drawn from what step 1 read: Users and context; Platforms; the app's areas, from its scope, and the navigation between them; Components (the stack's UI library, the app's existing ones); Wording (the UI's language, tone); a proposed Visual identity. What the existing app already does consistently is the rule; where screens disagree, the most widespread form becomes the rule and the others are UX/UI debt (Procedure step 6).
3. **The user validates them**, once, with a mockup of the main screen inside the navigation, in as few rounds as the tool's 4-question limit allows; their answers go into the reference.
4. **Add the reference** to the doc map (`acam-dev:documentation`).
