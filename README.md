# 🐾 Pixel Companion V2

An open-source Windows desktop pet application built with **Python** and **PySide6**.  
Adorable procedurally generated pixel-art companions live right on your desktop, interact with your mouse, perch on open windows, chase toys and laser pointers, and keep you company while you work!

## ✨ Features

- **9 Distinct Pixel-Art Companions**: `Cat`, `Dog`, `Bunny`, `Bird`, `Frog`, `Penguin`, `Dragon`, `Fish`, and `Slime` — each with cohesive 32×32 procedural pixel-art sprites, dark outlines, and multi-frame animations.
- **Species-Specific Physics**:
  - **Fish** swims gracefully across your screen with zero gravity.
  - **Bird & Dragon** alternate between walking and flying.
  - **Slime, Frog & Bunny** hop and bounce with species-tuned elasticity.
  - **Window Perching**: ground pets can land and walk along the top edge of active Windows applications.
- **Tactile Mouse Physics**: grab, drag, rotate with the mouse wheel, and toss your pets with momentum, inertia, and screen-edge bounces.
- **Rich Interactions & Toys**:
  - Toss **balls**, **yarn**, or drop **treats** directly on the desktop.
  - **Laser Pointer Mode** (`🔴 Laser`) — all pets chase the red dot!
  - **Confetti Party** (`🎉 Party`), **Tricks**, **Pet-to-Pet Greetings**, and **Friendship XP & Leveling**.
  - **Pixel Speech Bubbles** with smooth pop-in & typewriter animations (toggleable in Settings).
- **Pomodoro Focus Buddy**: built-in `25:00` Focus / `05:00` Break timer with celebrations.
- **Live Character Editor & Settings**: customize name, species, colors, size, personality, animation quality, activity intensity (`Calm` / `Normal` / `Lively`), and global hotkey (`Ctrl+Alt+P` to Show/Hide).

## 🚀 Quick Start (Windows)

### Option 1: Using batch scripts
```bat
install.bat
run.bat
```

### Option 2: Manual setup
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## 🧱 Project Structure

```text
pixel_companion_v2/
├── main.py                  # Application orchestrator, tray, toys, hotkey
├── animation/               # Procedural pixel-art sprite generator, engine & effects
├── physics/                 # 2D physics body, gravity, drag, bounce & multi-monitor bounds
├── pet/                     # Pet data model, needs, finite-state behavior AI & entity
├── interaction/             # Mouse throw handler, desktop toys & laser dot overlay
├── customization/           # Color palettes
├── ui/                      # Hub window, gallery, live editor, control panel & pet overlay
├── settings/                # Thread-safe atomic JSON settings manager
└── core/                    # Constants, event bus & Windows API integration
```

## 📄 License

This project is licensed under the [MIT License](LICENSE).
