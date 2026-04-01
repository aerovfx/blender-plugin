# Contributing to Pixibox 3D Blender Plugin

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to the project.

## Code of Conduct

Be respectful, inclusive, and professional in all interactions.

## How to Contribute

### Reporting Bugs

1. Check existing issues to avoid duplicates
2. Create a new issue with a clear title and description
3. Include:
   - Blender version
   - Plugin version
   - Python version
   - Steps to reproduce
   - Expected vs actual behavior
   - Screenshots/error messages

### Suggesting Features

1. Check existing issues and discussions
2. Create a feature request with:
   - Clear use case
   - Expected behavior
   - Why it's useful
   - Any alternative approaches

### Code Contributions

1. **Fork the repository**
   ```bash
   git clone https://github.com/YOUR_USERNAME/pixibox-3d-blender.git
   cd pixibox-3d-blender
   ```

2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Install development dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Make your changes**
   - Follow PEP 8 style guide
   - Use type hints for all functions
   - Write docstrings for modules, classes, and functions
   - Keep functions focused and testable

5. **Format code**
   ```bash
   black pixibox_addon/
   isort pixibox_addon/
   ```

6. **Lint code**
   ```bash
   flake8 pixibox_addon/ --max-line-length=100
   mypy pixibox_addon/
   ```

7. **Run tests**
   ```bash
   pytest tests/
   ```

8. **Commit your changes**
   ```bash
   git commit -m "feat: clear description of changes"
   ```

9. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

10. **Create a Pull Request**
    - Use a clear, descriptive title
    - Reference any related issues
    - Describe what changed and why
    - Include screenshots for UI changes

## Code Style

### Python Style Guide

- Use PEP 8 formatting
- Line length: 100 characters max
- Use type hints for all functions
- Use meaningful variable names

Example:
```python
def import_glb(filepath: str) -> Optional[bpy.types.Object]:
    """
    Import GLB file into current scene.

    Args:
        filepath: Path to GLB file

    Returns:
        Imported object or None if import failed

    Raises:
        FileNotFoundError: If file does not exist
        RuntimeError: If import fails
    """
    # Implementation...
```

### Docstring Format

Use Google-style docstrings:

```python
def function_name(arg1: str, arg2: int) -> bool:
    """
    Brief description.

    Longer description if needed.

    Args:
        arg1: Description of arg1
        arg2: Description of arg2

    Returns:
        Description of return value

    Raises:
        ValueError: When arg2 is negative
    """
```

## Testing

- Write unit tests for new features
- Place tests in `tests/` directory
- Use pytest framework
- Aim for 80%+ code coverage

Example test:
```python
import pytest
from pixibox_addon.api import PixiboxAPI

def test_api_health_check():
    api = PixiboxAPI(api_token="test_token")
    assert isinstance(api.health_check(), bool)
```

## Blender Compatibility

- Test with Blender 3.6 LTS and latest stable version
- Use only officially supported Blender Python API
- Avoid deprecated features
- Document any version-specific code

## Git Commit Messages

Follow conventional commits format:

```
type(scope): subject

body (optional)

footer (optional)
```

Types:
- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation
- **style**: Code style (formatting, missing semicolons, etc.)
- **refactor**: Code refactoring
- **perf**: Performance improvement
- **test**: Adding tests
- **chore**: Build process, dependencies

Examples:
```
feat(api): add model export functionality
fix(operators): handle missing API token error
docs(readme): add installation instructions
```

## Pull Request Process

1. Update README.md with any new features
2. Update version number in `__init__.py` and `setup.py`
3. Add entry to CHANGELOG.md
4. Ensure all tests pass
5. Request review from maintainers
6. Address feedback and update PR

## Development Setup

### Local Development

```bash
# Clone repository
git clone https://github.com/pixibox/pixibox-3d-blender.git
cd pixibox-3d-blender

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install pre-commit hooks (optional)
pip install pre-commit
pre-commit install
```

### Testing in Blender

1. Copy the addon to Blender's addons directory:
   ```bash
   cp -r pixibox_addon ~/.config/blender/3.6/scripts/addons/
   ```

2. Open Blender and enable the addon in preferences

3. Test functionality in 3D viewport

## Questions?

- Check existing issues and discussions
- Email: dev@pixibox.ai
- Discord: https://discord.gg/pixibox

---

Thank you for contributing to Pixibox 3D!
