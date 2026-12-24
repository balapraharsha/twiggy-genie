# Remote MCP verification

The stateless Streamable HTTP endpoint is https://twiggy-genie-one-gilt.vercel.app/mcp with no trailing slash. Use the production domain. All orders are simulated. Do not send a token to a different domain.

## Reproduce from the project root in PowerShell

Activate the environment from the README and seed the catalogue. Check https://twiggy-genie-one-gilt.vercel.app/availability first. The raw client uses Chennai. If it is closed, wait for service.

```powershell
$env:BASE_URL='https://twiggy-genie-one-gilt.vercel.app'
$env:DEMO_CITY='Chennai'
python probe.py
python wire4.py
```

probe.py uses the official Python SDK. It checks the 401 challenge and creates distinct accounts. wire4.py independently sends JSON-RPC over HTTP with an Accept header for JSON and event streams. It negotiates 2025-06-18, sends notifications/initialized, lists 11 tools and exercises eight. See [wire evidence](wire4.json). The structured envelope has ok, data and error. The result schema selects the menu, cart, review, individual receipt or order list payload for the named tool. Check both transport errors and ok before acting.

## Inspector Web · verified 24 December 2026

[Chrome capture](assets/service/inspector.png) · [Operation record](inspector.json)

Playwright operated the local MCP Inspector Web 2.13.0 interface against production over Streamable HTTP. A separate anonymous POST returned 401. With a fresh bearer, the GUI negotiated 2025-11-25, listed 11 tools and completed all eight mandatory operations. A ₹286 item from the search result was checked against its menu and added to an empty cart. The test verified the preview total before placement, matched the tracked order and cancelled it. The record excludes the credential, confirmation and order IDs.

## Reproduce in Inspector

Use a trusted local MCP Inspector. Start it on your machine with `npx @modelcontextprotocol/inspector` and open the local URL it prints. Keep the proxy token private. Generate an ephemeral agent token locally in a second PowerShell window.

```powershell
$body = @{diet='veg';allergens=@('peanuts');city='Chennai';budget=500} | ConvertTo-Json
$user = Invoke-RestMethod -Uri 'https://twiggy-genie-one-gilt.vercel.app/api/eval/token' -Method Post -ContentType 'application/json' -Body $body
Set-Clipboard -Value ('Bearer ' + $user.token)
```

1. Select Streamable HTTP, paste the exact endpoint above and add a custom Authorization header with the clipboard value. If the client supplies the Bearer prefix, enter the token alone once. Connect and clear the clipboard with `Set-Clipboard -Value ''`. Avoid synced clipboards.
2. In Tools, list tools, call search_restaurants with max_price 250 and copy a returned restaurant_id into get_menu. Use an eligible dish_id with quantity 1 in add_to_cart.
3. Inspect view_cart and preview_order. Only after reviewing the actual total, pass that confirmation_id to place_order. For totals above ₹2,000, confirm_high_value must rotate the ID before separate approval.
4. Call track_order and cancel_order with the resulting order_id promptly. A replay must fail. Disconnect and discard the bearer. The web UI, SDK and manual clients must use the same identity to share state.

Cursor and Claude Desktop remain untested. Clients requiring OAuth discovery need a different authentication integration. Do not paste a bearer into chat, repository configuration or screenshots.

