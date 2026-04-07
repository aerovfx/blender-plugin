# Changelog

All notable changes to Pixibox 3D Blender Plugin are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-04-01

### Added

- Complete Blender 3.6+ addon for AI-powered 3D generation
- Text-to-3D generation from text prompts
- Image-to-3D generation from image files
- Viewport render to generation (capture viewport and generate model)
- Multi-provider AI model support:
  - NVIDIA Edify 3D
  - Tencent Hunyuan 3D
  - Fal.ai models
  - Replicate models
- USD/USDA/USDZ import support
- USD/USDZ export for generated models
- Live Bridge WebSocket client for real-time synchronization
- Cloud library browser to import previous generations
- API client with full authentication and error handling
- Comprehensive UI panels with tabbed interface:
  - Generate tab for model creation
  - Browse tab for cloud library
  - Live Bridge tab for real-time sync
- Addon preferences panel for configuration:
  - API token management
  - API URL customization
  - Auto-import toggle
  - Live Bridge auto-connect option
- Full type hints and docstrings
- Error handling and user feedback system
- Multi-threading support for non-blocking operations

### Technical

- Python 3.10+ support
- Proper Blender API integration (bpy)
- RESTful HTTP API client
- WebSocket client for Live Bridge
- File I/O and temporary file management
- Material creation from textures
- Scene object management and manipulation
- Property system for scene state persistence

## [1.0.0] - 2026-03-15

### Added

- Initial Blender addon skeleton
- Basic UI framework
- API integration foundation

---

## Migration Guides

### From 1.0.0 to 2.0.0

No breaking changes. Simply update the addon and enable in preferences.

New features are automatically available:
- Live Bridge can be enabled in the new "Live Bridge" tab
- Browse tab provides access to cloud library
- Viewport generation available in Generate tab

---

## Known Issues

- Live Bridge requires `websocket-client` library (auto-installed via pip)
- Generation polling uses 2-second intervals (may take up to 10 minutes)
- USD import may not preserve all material properties
- Some complex meshes may require manual cleanup after import

## Future Roadmap

- [ ] Batch generation for multiple prompts
- [ ] Custom LoRA/checkpoint support
- [ ] Advanced mesh optimization tools
- [ ] Texture generation and painting
- [ ] Rigging and animation assistance
- [ ] Team collaboration features
- [ ] Marketplace for sharing models
- [ ] Plugin stability improvements
- [ ] Performance optimizations
- [ ] Extended USD format support

---

For more information, visit:
- GitHub: https://github.com/aerovfx/blender-plugin
- Documentation: https://pixibox.ai/plugins/blender/docs
- Support: support@pixibox.ai
