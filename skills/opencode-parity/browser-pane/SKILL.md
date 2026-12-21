# Browser Pane Skill

**Name:** Browser Pane  
**Description:** In-app browser preview/inspection tool for CN2 desktop - open localhost or web URLs, inspect DOM/console/network, verify UI changes.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** browser  
**Tags:** [browser, pane, preview, inspection, devtools, verification]

## When to Use

- Open `localhost` or any URL in embedded browser pane
- Inspect DOM, console errors, network requests
- Verify UI changes directly (click, type, screenshot, assert)
- Headless mode for CI/automation; headed mode for interactive debugging

## Prerequisites

- CN2 desktop app (Electron + React)
- Chromium embedded via `browser_use_cli.py` / CDP
- Python 3.11+

## How to Run

```bash
# Open URL in browser pane
cn2 browser-pane open "http://localhost:3000"

# Take screenshot
cn2 browser-pane screenshot --selector ".my-component"

# Execute JavaScript
cn2 browser-pane eval "document.title"

# Click element
cn2 browser-pane click ".submit-button"

# Type in input
cn2 browser-pane type "#email" "test@example.com"

# Get console logs
cn2 browser-pane logs

# Close pane
cn2 browser-pane close
```

## Procedure

### 1. Browser Pane Management

The skill manages a persistent browser pane in the CN2 desktop:
- Reuses existing Chromium instance (CDP connection)
- Opens in a dedicated tab/pane within desktop UI
- Supports multiple tabs within the pane

### 2. Inspection Capabilities

- **DOM Inspection**: Query selectors, get element properties, HTML
- **Console**: Read errors, warnings, logs; filter by level
- **Network**: View requests/responses, filter by type
- **Screenshots**: Full page or element screenshots
- **JavaScript Evaluation**: Execute arbitrary JS in page context

### 3. Verification Actions

- Click elements, type in inputs
- Wait for selectors, assertions
- Compare screenshots (visual regression)
- Extract data for CN2 context

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 browser-pane open <url>` | Open URL in pane |
| `cn2 browser-pane screenshot [--selector]` | Take screenshot |
| `cn2 browser-pane eval <js>` | Evaluate JavaScript |
| `cn2 browser-pane click <selector>` | Click element |
| `cn2 browser-pane type <selector> <text>` | Type in input |
| `cn2 browser-pane logs [--level]` | Get console logs |
| `cn2 browser-pane network [--filter]` | Get network requests |
| `cn2 browser-pane close` | Close pane |

## Verification

1. Start CN2 desktop
2. Run `cn2 browser-pane open "http://localhost:3000"`
3. Verify pane opens with page loaded
4. Run `cn2 browser-pane logs` → verify console output
5. Run `cn2 browser-pane click ".button"` → verify click works
6. Run `cn2 browser-pane screenshot` → verify screenshot saved

## Pitfalls

- Requires desktop app running (headless mode for CI)
- CDP connection must be established
- Cross-origin restrictions apply
- Heavy pages may slow down pane

## References

- [Chrome DevTools Protocol](https://chromedevtools.github.io/devtools-protocol/)
- [OpenCode browser integration](https://github.com/sst/opencode/blob/main/packages/opencode/src/browser.ts)
- [CN2 browser tools](tools/browser_*.py)