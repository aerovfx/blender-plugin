# Pixibox 3D Blender Plugin - Complete Index

## Project Overview

The **Pixibox 3D Blender Plugin** is a professional-grade addon that integrates AI-powered 3D model generation directly into Blender. It connects to the Pixibox.ai platform for Text-to-3D, Image-to-3D, and model comparison workflows.

**Version:** 2.0.0  
**License:** MIT  
**Requirements:** Blender 3.6+, Python 3.10+  
**Author:** Pixibox.ai

---

## File Organization

### Documentation Files (5)

| File | Purpose | Audience |
|------|---------|----------|
| **README.md** | Feature overview, installation, quick start guide | End users, contributors |
| **DEVELOPMENT.md** | Complete developer setup and workflow guide | Developers |
| **CONTRIBUTING.md** | Code standards, pull request process | Contributors |
| **CHANGELOG.md** | Version history and roadmap | Everyone |
| **INDEX.md** | This file - complete reference | Everyone |

### Core Addon Package (7 Python modules)

| File | Size | Purpose | Classes/Functions |
|------|------|---------|-------------------|
| **__init__.py** | 3.8 KB | Addon initialization, registration, properties | `register()`, `unregister()`, bl_info, scene properties |
| **api.py** | 8.1 KB | REST API client for Pixibox.ai | `PixiboxAPI` class with 10 methods |
| **bridge.py** | 6.1 KB | WebSocket client for Live Bridge | `PixiboxBridge` class with async connection |
| **operators.py** | 11.0 KB | Blender operator classes | 6 operator classes (OT_generate, OT_import_generation, etc.) |
| **panels.py** | 8.5 KB | UI panels and preferences | 3 panel classes + preferences |
| **utils.py** | 7.2 KB | Utility functions | 10+ helper functions for import/export/rendering |
| **py.typed** | 0.1 KB | PEP 561 type hints marker | (Marker file) |

### Configuration Files (3)

| File | Purpose |
|------|---------|
| **setup.py** | Python package configuration, dependencies, metadata |
| **requirements.txt** | Runtime Python dependencies (Pillow, websocket-client) |
| **.gitignore** | Git ignore patterns for Python/Blender projects |

### Reference Files (3)

| File | Purpose |
|------|---------|
| **LICENSE** | MIT license header |
| **PROJECT_STRUCTURE.txt** | Directory layout and component overview |
| **py.typed** | Marker for PEP 561 type hints support |

---

## Core Components

### 1. API Client (`api.py` - 8.1 KB)

**Class:** `PixiboxAPI`

Handles all HTTP communication with Pixibox.ai backend.

**Key Methods:**
- `generate(mode, prompt, model, image_path)` - Create 3D models
- `get_generation(generation_id)` - Check generation status
- `download_model(generation_id, format)` - Download generated models
- `list_generations(limit, offset)` - List all user generations
- `export_generation(generation_id, format)` - Convert formats
- `get_user_info()` - User profile data
- `check_quota()` - Generation limits
- `list_models()` - Available AI models
- `health_check()` - Connection test

**Authentication:** Bearer token in Authorization header

---

### 2. Live Bridge Client (`bridge.py` - 6.1 KB)

**Class:** `PixiboxBridge`

WebSocket client for real-time generation synchronization.

**Features:**
- Non-blocking connection (threading)
- Automatic reconnection with exponential backoff
- Generation completion callbacks
- Message sending capability

**Key Methods:**
- `connect()` - Establish WebSocket connection
- `disconnect()` - Close connection
- `reconnect()` - Reconnect after disconnection
- `send_message(type, data)` - Send custom messages
- `status` property - Connection status

---

### 3. Blender Operators (`operators.py` - 11.0 KB)

**6 Operator Classes:**

1. **PIXIBOX_OT_generate**
   - Generate 3D models from text or image
   - Polls for completion (10-minute timeout)
   - Auto-imports completed models

2. **PIXIBOX_OT_generate_from_viewport**
   - Renders viewport to image
   - Sends render to Image-to-3D
   - Returns generation ID for monitoring

3. **PIXIBOX_OT_import_generation**
   - Import models from cloud library
   - Downloads GLB format
   - Auto-centers imported objects

4. **PIXIBOX_OT_export_usd**
   - Export selected objects as USD/USDZ
   - File browser dialog
   - Format selection

5. **PIXIBOX_OT_bridge_reconnect**
   - Establish Live Bridge connection
   - Handles generation sync
   - Status reporting

6. **PIXIBOX_OT_bridge_disconnect**
   - Close Live Bridge connection
   - Clean state management

---

### 4. UI Panels (`panels.py` - 8.5 KB)

**3 Panel Classes:**

1. **PIXIBOX_PT_main_panel**
   - Main sidebar panel (N-panel)
   - Three tabs: Generate | Browse | Live Bridge
   - Dynamic content based on tab

2. **PIXIBOX_PT_settings**
   - Settings sub-panel
   - Export options
   - Preferences access

3. **PixiboxAddonPreferences**
   - Addon preferences dialog
   - API token input (password field)
   - API URL customization
   - Auto-import toggle
   - Live Bridge auto-connect option

**Additional Operators:**
- `PIXIBOX_OT_test_connection` - Verify API connectivity
- `PIXIBOX_OT_set_model` - Select AI model

---

### 5. Utilities (`utils.py` - 7.2 KB)

**Helper Functions:**

Model Import/Export:
- `import_glb(filepath)` - Import GLB files
- `import_usd(filepath)` - Import USD/USDA files
- `export_usd(objects, filepath, format)` - Export as USD/USDZ

Rendering:
- `get_viewport_render()` - Capture viewport as PIL Image

Scene Manipulation:
- `scale_object(obj, scale)` - Uniform scaling
- `center_object(obj)` - Center at world origin
- `create_material_from_image(image_path)` - Create material from texture

Configuration:
- `get_addon_preferences()` - Access addon settings
- `get_api_config()` - Get API token and URL

Logging:
- `log_message(message, level)` - Print to console
- `show_notification(message, title)` - UI popup notification

---

### 6. Addon Initialization (`__init__.py` - 3.8 KB)

**Metadata (bl_info):**
```python
{
    "name": "Pixibox 3D",
    "version": (2, 0, 0),
    "blender": (3, 6, 0),
    "category": "3D View",
    "support": "COMMUNITY",
}
```

**Registration:**
- `register()` - Register all classes
- `unregister()` - Cleanup on disable

**Scene Properties:**
- `pixibox_generation_mode` - TEXT or IMAGE
- `pixibox_text_prompt` - User's prompt string
- `pixibox_image_path` - Selected image file path
- `pixibox_selected_model` - AI model identifier
- `pixibox_is_generating` - Generation in progress flag
- `pixibox_bridge_connected` - Live Bridge status

---

## Installation Guide

### For Users

1. **Download addon**
   ```bash
   git clone https://github.com/aerovfx/blender-plugin.git
   ```

2. **Install to Blender addons folder**

   **Windows:**
   ```
   C:\Users\%USERNAME%\AppData\Roaming\Blender Foundation\Blender\3.6\scripts\addons\
   ```

   **macOS:**
   ```
   ~/Library/Application Support/Blender/3.6/scripts/addons/
   ```

   **Linux:**
   ```
   ~/.config/blender/3.6/scripts/addons/
   ```

3. **Enable in Blender**
   - Preferences → Add-ons
   - Search "Pixibox"
   - Enable checkbox
   - Configure API token

### For Developers

See **DEVELOPMENT.md** for complete setup instructions including:
- Virtual environment setup
- Dependency installation
- Code formatting and linting
- Testing procedures

---

## Feature Matrix

| Feature | Status | Module |
|---------|--------|--------|
| Text-to-3D Generation | ✓ | operators.py |
| Image-to-3D Generation | ✓ | operators.py |
| Viewport to 3D | ✓ | operators.py |
| Multi-Model Selection | ✓ | panels.py |
| GLB Import | ✓ | utils.py |
| USD Import/Export | ✓ | utils.py |
| Cloud Library Browse | ✓ | panels.py, api.py |
| Live Bridge Sync | ✓ | bridge.py, operators.py |
| Generation Polling | ✓ | operators.py |
| API Token Management | ✓ | panels.py |
| Error Handling | ✓ | All modules |
| User Notifications | ✓ | utils.py, operators.py |

---

## API Reference Quick Start

### Generate Model
```python
from pixibox_addon.api import PixiboxAPI

api = PixiboxAPI(api_token="your-token")
result = api.generate(
    mode="text-to-3d",
    prompt="a wooden chair",
    model="nvidia-edify"
)
print(f"Generation ID: {result['id']}")
```

### Check Status
```python
gen = api.get_generation(result['id'])
if gen['status'] == 'completed':
    model_path = api.download_model(gen['id'], format='glb')
    print(f"Model ready at: {model_path}")
```

### Live Bridge
```python
from pixibox_addon.bridge import PixiboxBridge

def on_gen(data):
    print(f"New generation: {data}")

bridge = PixiboxBridge(api_token="token", on_generation=on_gen)
bridge.connect()
# ... wait for generations from pixibox.ai ...
bridge.disconnect()
```

---

## Code Statistics

| Metric | Value |
|--------|-------|
| Total Files | 22 |
| Python Modules | 7 |
| Source Lines of Code | ~1,500 |
| Documentation Lines | ~1,200 |
| Type Hints Coverage | 100% |
| Docstring Coverage | 100% |
| Blender Operators | 6 |
| UI Panels | 3 |

---

## Compliance & Standards

- **Python:** PEP 8, PEP 484 (type hints)
- **Blender:** Official API conventions
- **Docstrings:** Google style (PEP 257)
- **License:** MIT
- **Testing:** pytest framework ready
- **Type Checking:** mypy compatible

---

## Support & Resources

| Resource | URL |
|----------|-----|
| GitHub | https://github.com/aerovfx/blender-plugin |
| Documentation | https://pixibox.ai/plugins/blender/docs |
| API Docs | https://pixibox.ai/plugins/blender/docs |
| Blender API | https://docs.blender.org/api/current/ |
| Issues | https://github.com/aerovfx/blender-plugin/issues |
| Discord | https://discord.gg/pixibox |
| Email | support@pixibox.ai |

---

## Version History

### v2.0.0 (2026-04-01) - Current
- Complete rewrite with Live Bridge
- USD import/export support
- Tabbed UI interface
- Full type hints
- Comprehensive documentation

### v1.0.0 (2026-03-15)
- Initial release skeleton
- Basic API integration
- UI framework

---

## Next Steps

1. **Set up development environment** → See DEVELOPMENT.md
2. **Read contribution guidelines** → See CONTRIBUTING.md
3. **Review code standards** → See DEVELOPMENT.md
4. **Install addon** → See README.md
5. **Configure API token** → Get from pixibox.ai account
6. **Test features** → Generate your first model!

---

**Last Updated:** 2026-04-01  
**Maintained by:** Pixibox.ai Development Team  
**Status:** Production Ready
