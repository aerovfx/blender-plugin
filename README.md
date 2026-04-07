# Pixibox 3D Blender Plugin

Generate stunning 3D models directly in Blender using AI. Compare models from multiple AI providers, import generations, and sync in real-time with Live Bridge.

## Features

- **AI-Powered Generation** — Text-to-3D and Image-to-3D using multiple AI providers (NVIDIA Edify, Tencent Hunyuan, Fal.ai, and more)
- **Multi-Model Comparison** — Generate from the same prompt across different AI models and compare results side-by-side
- **USD Import/Export** — Seamless USD/USDA/USDZ import and export for interoperability
- **Live Bridge** — Real-time synchronization between Pixibox.ai web platform and Blender viewport
- **Viewport Generate** — Render your current viewport and send it to AI for model generation
- **Cloud Library** — Browse and import all your Pixibox.ai generations directly into Blender
- **Scene Browser** — Organized scene management with metadata and version history

## Requirements

- **Blender** 3.6.0 or later
- **Python** 3.10 or later (included with Blender)
- **Internet connection** for cloud features

## Installation

1. **Download** the plugin:
   ```bash
   git clone https://github.com/aerovfx/blender-plugin.git
   ```

2. **Copy to Blender Add-ons folder**:

   **Windows:**
   ```
   C:\Users\%USERNAME%\AppData\Roaming\Blender Foundation\Blender\3.6\scripts\addons\
   ```

   **macOS:**
   ```
   /Users/$USER/Library/Application Support/Blender/3.6/scripts/addons/
   ```

   **Linux:**
   ```
   ~/.config/blender/3.6/scripts/addons/
   ```

3. **Enable in Blender**:
   - Open Blender
   - Go to `Edit` → `Preferences` → `Add-ons`
   - Search for "Pixibox"
   - Click the checkbox to enable
   - Configure your **API Token** in addon preferences

## Quick Start

### 1. Configure API Token

1. In Blender Preferences → Add-ons → Pixibox 3D
2. Enter your Pixibox.ai API token (get one at https://pixibox.ai/account)
3. (Optional) Update API URL if using self-hosted instance

### 2. Text-to-3D Generation

1. Open the Pixibox panel (press `N` in 3D Viewport, look for "Pixibox" tab)
2. Select the **Generate** tab
3. Choose your AI model from the dropdown
4. Enter a text prompt (e.g., "a futuristic spacecraft")
5. Click **Generate Model**
6. Monitor progress in the status bar
7. When complete, the model appears in your scene

### 3. Image-to-3D Generation

1. In the Pixibox panel, select **Image-to-3D** mode
2. Click **Choose Image** and select a PNG/JPG from your computer
3. Select your AI model
4. Click **Generate Model**
5. The generated model imports automatically

### 4. Viewport Generate

1. Render your current viewport (press `F12`)
2. In the Pixibox panel, click **Generate from Viewport**
3. Choose an AI model and confirm
4. Your viewport render is sent to generate a new 3D model

### 5. Import from Cloud

1. Select the **Browse** tab
2. View all your Pixibox.ai generations
3. Click **Import** on any generation
4. Choose import format (GLB, USD)
5. Model imports into your current scene

### 6. Live Bridge (Real-time Connection)

Live Bridge creates a persistent WebSocket connection between Blender and pixibox.ai, enabling one-click push from the web UI directly into your Blender viewport.

#### How it works

```
pixibox.ai  ──Socket.IO──▶  Server /bridge namespace  ──▶  Blender Plugin
   (web UI)                    (relays dcc_push)            (auto-imports GLB)
```

When the bridge is active, the pixibox.ai web app shows a **green dot** next to "Blender" in the **Publish to DCC Tools** panel — confirming the live connection.

#### Setup

1. **Get your API key**: Go to https://pixibox.ai/account → **API Tokens** tab → create a **DCC Plugin Key** (starts with `px_live_`)
2. **Configure in Blender**: Open Blender → `Edit` → `Preferences` → `Add-ons` → `Pixibox 3D` → paste the API key into the **API Token** field
3. **Set the server URL**: Enter `https://pixibox.ai` as the API URL (default)
4. **Connect**: In the 3D Viewport, press `N` → Pixibox tab → click **Connect Bridge**

#### Connection Status

| Web UI Indicator | Meaning |
|------------------|---------|
| 🟢 Green pulsing dot | Blender is connected and ready to receive models |
| ⚫ Gray dot | Blender is not connected — click to see setup instructions |
| "v2.1.0" badge | Plugin version reported by the bridge handshake |

#### Push Models from Web to Blender

1. On https://pixibox.ai/create, add 3D models to your scene
2. In the **Publish to DCC Tools** section, find **Blender** with the green dot
3. Click the **→ GLB** button
4. The model downloads and imports into Blender automatically (no file dialogs, no manual steps)

#### Troubleshooting Connection

| Problem | Solution |
|---------|----------|
| Gray dot in web UI | Check that Blender is running, addon is enabled, and bridge is connected |
| "Invalid API key" | Regenerate a DCC Plugin Key at pixibox.ai/account (must start with `px_live_`) |
| Connection drops | The bridge auto-reconnects every 5s; check internet/firewall |
| Models don't appear | Ensure "Auto Import" is enabled in addon preferences |

### 7. USD Export

1. Select your model in the 3D Viewport
2. In the Pixibox panel, click **Export as USD**
3. Choose format: USDA (text) or USDZ (compressed)
4. Select save location
5. Model is exported to the specified file

## Usage Examples

### Example 1: Quick Iteration
```
Text: "a wooden chair with curved arms"
Model: NVIDIA Edify 3D
→ Generate → Compare with Hunyuan → Select best → Export USD
```

### Example 2: Multi-Provider Comparison
```
1. Generate Text-to-3D with NVIDIA Edify
2. Import same prompt result from Fal.ai
3. Import from Tencent Hunyuan
4. Arrange side-by-side
5. Vote on best (contributes to Pixibox leaderboard)
```

### Example 3: Real-time Collaboration
```
1. Connect Live Bridge
2. Team member generates models on pixibox.ai web
3. Models appear in your Blender scene instantly
4. Continue modeling while synced
```

## Settings

Access addon settings in `Blender Preferences` → `Add-ons` → `Pixibox 3D`:

| Setting | Description | Default |
|---------|-------------|---------|
| API Token | Your DCC Plugin Key (`px_live_…`) from pixibox.ai/account | (required) |
| API URL | Pixibox.ai server URL | `https://pixibox.ai` |
| Auto Import | Auto-import generated models when bridge receives them | Enabled |
| Live Bridge Auto-Connect | Reconnect bridge on Blender startup | Enabled |

## Troubleshooting

### "Invalid API Token"
- DCC plugins require an **Enterprise API key** (starts with `px_live_`), not a personal token
- Go to https://pixibox.ai/account → **API Tokens** → **DCC Plugin Keys** → create a new key
- Copy the full key and paste it in Blender addon preferences

### "Connection Failed"
- Check internet connection
- Verify API URL is `https://pixibox.ai` (not the old `api.pixibox.ai`)
- Check firewall/VPN settings — the plugin connects via WebSocket (wss://pixibox.ai/socket.io/)

### "Generation Timeout"
- Large models may take 2-5 minutes
- Check Pixibox.ai dashboard for generation status
- Try a simpler prompt or smaller model

### "Live Bridge Disconnected"
- Enable "Live Bridge Auto-Connect" in addon preferences
- Click **Reconnect** button in the Pixibox N-panel
- Check the **Publish to DCC Tools** section on pixibox.ai — if the dot is gray, the bridge is not connected
- The bridge uses Socket.IO v4 protocol over WebSocket — ensure `wss://` is not blocked by your network

## API Reference

See `pixibox_addon/api.py` for full API client documentation.

### Generate Model
```python
from pixibox_addon.api import PixiboxAPI

api = PixiboxAPI(api_token="your-token")
result = api.generate(
    mode="text-to-3d",  # or "image-to-3d"
    prompt="a futuristic robot",
    model="nvidia-edify",
    image_path=None  # path to image for image-to-3d
)
```

### List Generations
```python
generations = api.list_generations(limit=20, offset=0)
for gen in generations:
    print(f"{gen['id']}: {gen['prompt']}")
```

### Download Model
```python
filepath = api.download_model(
    generation_id="gen_abc123",
    format="glb"  # or "usd"
)
```

## Screenshots

### Generate Tab
![Generate UI](docs/screenshots/generate-tab.png)

### Live Bridge Status
![Live Bridge](docs/screenshots/live-bridge.png)

### Cloud Library
![Browse Tab](docs/screenshots/browse-tab.png)

## Support

- Documentation: https://pixibox.ai/plugins/blender/docs
- Report Issues: https://github.com/aerovfx/blender-plugin/issues
- Discord: https://discord.gg/pixibox
- Email: support@pixibox.ai

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! See CONTRIBUTING.md for guidelines.

---

**Made with passion for 3D creators** — [Pixibox.ai](https://pixibox.ai)
