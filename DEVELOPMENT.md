# Development Guide - Pixibox 3D Blender Plugin

Complete guide for setting up, developing, and testing the Pixibox 3D Blender addon.

## Prerequisites

- **Blender** 3.6+ (download from https://www.blender.org)
- **Python** 3.10+ (included with Blender)
- **Git** for version control
- **Code editor** (VS Code recommended)

## Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/pixibox/pixibox-3d-blender.git
cd pixibox-3d-blender
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Install for Blender

Copy addon to Blender's addon directory:

**Windows:**
```bash
xcopy pixibox_addon %APPDATA%\Blender Foundation\Blender\3.6\scripts\addons\pixibox_addon /E
```

**macOS:**
```bash
cp -r pixibox_addon ~/Library/Application\ Support/Blender/3.6/scripts/addons/
```

**Linux:**
```bash
cp -r pixibox_addon ~/.config/blender/3.6/scripts/addons/
```

### 4. Enable in Blender

1. Open Blender
2. Edit → Preferences → Add-ons
3. Search for "Pixibox"
4. Click checkbox to enable
5. Expand and configure API token

## File Organization

```
pixibox_addon/
├── __init__.py           # Addon metadata, registration
├── api.py               # API client implementation
├── bridge.py            # WebSocket client for Live Bridge
├── operators.py         # Blender operator classes
├── panels.py            # UI and preferences panels
├── utils.py             # Helper functions
└── py.typed             # Type hints marker
```

## Key Classes

### PixiboxAPI (api.py)

Main client for communicating with Pixibox.ai backend.

```python
from pixibox_addon.api import PixiboxAPI

api = PixiboxAPI(api_token="your-token")

# Generate model
result = api.generate(
    mode="text-to-3d",
    prompt="a wooden chair",
    model="nvidia-edify"
)

# Get generation status
gen = api.get_generation(result["id"])

# Download model
path = api.download_model(gen["id"], format="glb")

# List generations
gens = api.list_generations(limit=20)
```

### PixiboxBridge (bridge.py)

WebSocket client for real-time synchronization.

```python
from pixibox_addon.bridge import PixiboxBridge

def on_generation(data):
    print(f"Got generation: {data}")

bridge = PixiboxBridge(
    api_token="token",
    on_generation=on_generation
)

bridge.connect()
# ... do stuff ...
bridge.disconnect()
```

### Blender Operators (operators.py)

Operator classes that handle Blender actions.

```python
from pixibox_addon.operators import PIXIBOX_OT_generate

# Operators are registered automatically by __init__.py
# They appear in Blender's operator system as:
# pixibox.generate
# pixibox.generate_from_viewport
# pixibox.import_generation
# pixibox.export_usd
# pixibox.bridge_reconnect
# pixibox.bridge_disconnect
```

### UI Panels (panels.py)

Panel classes for the 3D View sidebar.

```python
from pixibox_addon.panels import PIXIBOX_PT_main_panel

# Main panel appears in 3D View sidebar (N-panel)
# Has tabs: Generate, Browse, Live Bridge
# Access via Preferences for API token configuration
```

## Development Workflow

### Making Changes

1. Edit files in `pixibox_addon/`
2. Follow PEP 8 style
3. Add type hints
4. Update docstrings
5. Format code: `black pixibox_addon/`
6. Lint: `flake8 pixibox_addon/`
7. Check types: `mypy pixibox_addon/`

### Testing Changes in Blender

1. Edit source files
2. Reload addon in Blender:
   - Disable addon in Preferences
   - Enable addon in Preferences
   - Or restart Blender

### Debug Output

Enable Blender system console to see print() statements:

**Windows:**
- Launch Blender from cmd.exe or PowerShell

**macOS:**
```bash
/Applications/Blender.app/Contents/MacOS/Blender --debug
```

**Linux:**
```bash
blender --debug
```

View console messages via `pixibox_addon.utils.log_message()`.

## API Reference

### PixiboxAPI Methods

```python
api = PixiboxAPI(api_token, api_url="https://api.pixibox.ai")

# Generate 3D model
api.generate(mode, prompt, model, image_path)

# Get generation details
api.get_generation(generation_id)

# List all generations
api.list_generations(limit=20, offset=0)

# Download generated model
api.download_model(generation_id, format="glb")

# Export to different format
api.export_generation(generation_id, format="usd")

# Get user info
api.get_user_info()

# Check generation quota
api.check_quota()

# List available models
api.list_models()

# Test connection
api.health_check()
```

### Scene Properties

Properties available on `bpy.context.scene`:

```python
scene = bpy.context.scene

scene.pixibox_generation_mode        # "TEXT" or "IMAGE"
scene.pixibox_text_prompt            # User's text prompt
scene.pixibox_image_path             # Path to image file
scene.pixibox_selected_model         # AI model ID
scene.pixibox_is_generating          # Generation in progress?
scene.pixibox_bridge_connected       # Bridge status
```

## Adding New Features

### Example: Add New AI Model

1. Update `setup.py` with documentation reference
2. Add model to API if needed
3. Update panels.py model list
4. Update README.md

### Example: Add New Operator

1. Create class in `operators.py` inheriting from `bpy.types.Operator`
2. Implement `execute()` and optionally `modal()`
3. Use `bl_idname` format: `pixibox.operation_name`
4. Register in `__init__.py` via `_register_class()`
5. Add UI button in `panels.py`

```python
class PIXIBOX_OT_my_operation(Operator):
    bl_idname = "pixibox.my_operation"
    bl_label = "My Operation"
    bl_description = "What it does"

    def execute(self, context):
        # Implementation
        return {"FINISHED"}
```

### Example: Add New Panel

1. Create class in `panels.py` inheriting from `Panel`
2. Use `bl_idname` format: `PIXIBOX_PT_panel_name`
3. Set `bl_space_type`, `bl_region_type`, `bl_category`
4. Implement `draw()` method
5. Register in `__init__.py`

```python
class PIXIBOX_PT_my_panel(Panel):
    bl_label = "My Panel"
    bl_idname = "PIXIBOX_PT_my_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Pixibox"

    def draw(self, context):
        layout = self.layout
        layout.label(text="Hello!")
```

## Testing

### Unit Tests

Run tests with pytest:

```bash
pytest tests/
pytest tests/test_api.py -v
pytest --cov=pixibox_addon
```

### Manual Testing

1. Enable addon in Blender
2. Open 3D View (press N for sidebar)
3. Click "Pixibox" tab
4. Test each feature:
   - Enter text prompt
   - Click "Generate Model"
   - Monitor progress
   - Check viewport for imported model
   - Test USD export
   - Test Live Bridge

## Troubleshooting

### Addon Not Showing

- Verify correct addon folder
- Check bl_info is valid
- Check Python syntax: `python -m py_compile pixibox_addon/*.py`
- Check Blender console for errors
- Try restarting Blender

### API Connection Failed

- Verify API token is correct
- Check internet connection
- Verify API URL in preferences
- Run health check: `api.health_check()`

### Live Bridge Not Connecting

- Install websocket-client: `pip install websocket-client`
- Check WebSocket URL format
- Verify authentication token
- Check browser console for errors

### Import Failed

- Verify file exists
- Check file format (GLB, USD, USDA)
- Check Blender console for error messages
- Try importing with Blender's native importer first

## Performance Tips

1. **Cache API results** - Store generation lists locally
2. **Use async operations** - Offload heavy work to threads
3. **Batch operations** - Group multiple imports
4. **Optimize meshes** - Use mesh cleanup after import
5. **Manage memory** - Clean up temporary files

## Release Process

1. Update version in `__init__.py` and `setup.py`
2. Update CHANGELOG.md
3. Run tests: `pytest tests/`
4. Format code: `black pixibox_addon/`
5. Lint: `flake8 pixibox_addon/`
6. Type check: `mypy pixibox_addon/`
7. Build: `python setup.py sdist bdist_wheel`
8. Tag release: `git tag v2.0.0`
9. Push: `git push --tags`

## Resources

- **Blender Python API**: https://docs.blender.org/api/current/
- **Blender Add-on Guide**: https://docs.blender.org/manual/en/latest/addons/
- **Pixibox API Docs**: https://docs.pixibox.ai/api
- **PEP 8 Style Guide**: https://pep8.org/

## Support

- GitHub Issues: https://github.com/pixibox/pixibox-3d-blender/issues
- Discord: https://discord.gg/pixibox
- Email: dev@pixibox.ai

---

Happy coding!
