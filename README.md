
<div align="center">

# 🎧 SONIQ AI

### Your Music. Your Mood. Your World.

**An intelligent music discovery, recommendation and listening platform.**

Discover music differently with personalized recommendations, multilingual discovery, audio intelligence, social connectivity and immersive listening experiences.

![Version](https://img.shields.io/badge/Version-2.6.1-A78BFA?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

![AI Powered](https://img.shields.io/badge/AI-Powered-8B5CF6?style=flat-square)
![Architecture](https://img.shields.io/badge/Architecture-Full_Stack-blue?style=flat-square)
![Interface](https://img.shields.io/badge/Interface-Responsive-purple?style=flat-square)
![Security](https://img.shields.io/badge/Security-Role_Based_Access-green?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Web_Application-orange?style=flat-square)

[Overview](#overview) •
[Features](#key-features) •
[Architecture](#system-architecture) •
[Installation](#getting-started) •
[Security](#security-and-privacy) •
[Roadmap](#future-roadmap)

</div>

---

## Overview

**SONIQ AI** is a full-stack, AI-assisted music discovery and recommendation platform developed to deliver a personalized, interactive and intelligent listening experience.

The platform combines recommendation algorithms, audio analysis, multilingual music discovery, external music provider integrations, social networking and centralized catalogue management within a unified web application.

SONIQ AI provides dedicated portals for listeners, artists and administrators, supported by a modular backend architecture, secure authentication and a responsive music player interface.

The project demonstrates the practical application of artificial intelligence, full-stack web development, RESTful APIs, database management, audio processing and automated software testing.

---

## Project Vision

Music is more than entertainment. It reflects emotions, cultures, preferences and personal experiences.

SONIQ AI aims to make music discovery more meaningful by combining intelligent technology with a personalized listening environment that adapts to individual interests.

### Core Objectives

- Deliver intelligent and personalized music recommendations.
- Support multilingual and multicultural music discovery.
- Integrate audio analysis and AI-assisted music intelligence.
- Enable collaborative and social listening experiences.
- Provide centralized music catalogue administration.
- Maintain secure and privacy-conscious account management.
- Deliver an accessible and responsive user experience.

---

## Key Features

### Intelligent Music Recommendations

- Personalized music discovery.
- Preference-based recommendation engine.
- Mood-based music suggestions.
- Language and genre-based recommendations.
- Listening history analysis.
- Music preference evolution.
- AI-assisted playlist creation.
- Intelligent music discovery tools.

### Music Discovery and Playback

- Music discovery dashboard.
- Search across songs, artists and music categories.
- Custom music player.
- Playback queue management.
- Shuffle and repeat controls.
- Volume and progress controls.
- Favourite songs.
- Personalized music library.
- Playlist creation and management.
- Recently played tracks.
- Lyrics and playback utilities where supported.

### Multilingual Music Experience

SONIQ AI supports music discovery across multiple languages, including:

| Language | Music Categories |
|----------|-----------------|
| English | Pop, Rock, Hip-Hop, Electronic |
| Hindi | Bollywood, Indie, Classical |
| Telugu | Tollywood, Melody, Regional |
| Korean / K-pop | K-pop, Ballads, Korean Indie |
| Arabic | Arabic Pop, Traditional, Contemporary |
| Custom Languages | Administrator-managed categories |

Users can personalize their listening experience by selecting multiple preferred languages.

Administrators can extend the catalogue by creating additional language categories.

### External Music Integrations

SONIQ AI integrates multiple music discovery providers through a dedicated provider architecture.

| Provider | Integration |
|----------|-------------|
| YouTube | Music search and authorized embedded playback |
| iTunes | Music discovery and promotional previews |
| Deezer | Music catalogue search with fallback support |
| Jamendo | Licensed music discovery with optional API configuration |
| Local Catalogue | Authorized audio uploads and playback |

External provider availability, playback capabilities and content access depend on the respective service policies and API configuration.

### AI Studio and Audio Intelligence

- Audio feature extraction.
- Audio recognition tools.
- Mood-oriented music analysis.
- AI-assisted music exploration.
- Voice-related interaction capabilities.
- Intelligent listening insights.
- Optional local AI integrations.

Some advanced capabilities require additional dependencies, hardware permissions or external model configuration.

### Social Listening

- Friends and social connections.
- Music sharing.
- Collaborative playlists.
- Listening rooms.
- Jam and Blend experiences.
- Listening challenges.
- Achievements and badges.
- Social notifications.
- Personalized listening statistics.

### Personalization and Appearance

- Dark and light interfaces.
- Custom accent colours.
- Dynamic mood-based appearance.
- Multiple visual themes.
- Responsive layouts.
- Reduced-motion preferences.
- Accessibility-oriented settings.
- Automatic low-performance mode.
- Customizable listening environment.

---

## One Platform, Three Experiences

### Listener Portal

A personalized environment for discovering, organizing and experiencing music.

**Core capabilities:**

- Secure registration and login.
- Personalized Home dashboard.
- Music search and discovery.
- Personal music library.
- Liked songs and playlists.
- Social and collaborative listening.
- Listening analytics.
- Account and appearance settings.

### Artist Portal

A dedicated workspace for artists to manage their musical presence.

**Core capabilities include:**

- Artist profiles.
- Track management.
- Music uploads.
- Release management.
- Audience insights.
- Artist application and verification workflows.
- Profile customization.

### Administrator Portal

A centralized management environment for platform administration.

**Core capabilities:**

- Administrator authentication.
- User and role management.
- Music catalogue management.
- Authorized audio uploads.
- Dynamic language management.
- Artist and album management.
- Genre, mood and activity categories.
- External provider integration.
- Content moderation.
- Track takedown and restoration.
- Database health monitoring.
- Administrative audit records.
- Platform analytics.

---

## User Interface

SONIQ AI uses a modern music-focused design system inspired by contemporary streaming applications while maintaining its own branding, colour palette and identity.

The interface includes:

- Multi-panel desktop dashboard.
- Compact navigation.
- Music discovery shelves.
- Artwork-based cards.
- Persistent music player.
- Now Playing and queue interfaces.
- Dedicated authentication pages.
- Responsive mobile layouts.
- Consistent visual components.

<!--
Add actual application screenshots to:
docs/screenshots/

Then enable the following section:

### Music Dashboard

![Music Dashboard](docs/screenshots/dashboard.png)

### Music Discovery

![Music Discovery](docs/screenshots/discover.png)

### Administrator Dashboard

![Administrator Dashboard](docs/screenshots/admin.png)

### Mobile Experience

![Mobile Experience](docs/screenshots/mobile.png)
-->

---

## System Architecture

SONIQ AI follows a modular full-stack architecture that separates the presentation layer, application services, recommendation logic and persistent storage.

```mermaid
flowchart TD

    A[Listener Portal]
    B[Artist Portal]
    C[Administrator Portal]

    A --> D[Frontend Application]
    B --> D
    C --> D

    D --> E[FastAPI REST API]

    E --> F[Authentication and Authorization]
    E --> G[Recommendation Engine]
    E --> H[Music Catalogue Service]
    E --> I[Audio Intelligence Engine]
    E --> J[Social and Analytics Services]
    E --> K[External Provider Gateway]

    F --> L[(SQLite Database)]
    G --> L
    H --> L
    J --> L

    I --> M[NumPy and Librosa]

    K --> N[YouTube]
    K --> O[iTunes]
    K --> P[Deezer]
    K --> Q[Jamendo]

    H --> R[Authorized Audio Storage]
```

### Application Workflow

```mermaid
flowchart LR

    A[User Registration] --> B[Language Preferences]
    B --> C[Music Discovery]
    C --> D[Music Playback]
    D --> E[Listening Activity]
    E --> F[Preference Analysis]
    F --> G[Personalized Recommendations]
    G --> C
```

---

## Technology Stack

| Layer | Technologies |
|-------|-------------|
| Frontend | HTML5, CSS3, JavaScript |
| UI Framework | Tailwind CSS |
| Backend | Python, FastAPI |
| Application Server | Uvicorn |
| Database | SQLite |
| Database Toolkit | SQLAlchemy, Alembic |
| Numerical Computing | NumPy |
| Audio Processing | Librosa, SoundFile |
| Image Processing | Pillow |
| API Communication | REST APIs, HTTPX |
| Authentication | Argon2 Password Hashing |
| External Integrations | YouTube, iTunes, Deezer, Jamendo |
| Optional AI Integration | Ollama and compatible local models |
| Testing | Pytest, Playwright |
| Accessibility Testing | axe-core |
| Version Control | Git and GitHub |

---

## Core Modules

| Module | Responsibility |
|--------|----------------|
| Authentication | Registration, login and account management |
| Authorization | Role-based access and protected operations |
| Recommendation Engine | Personalized music discovery |
| Catalogue Management | Tracks, artists, albums and categories |
| Provider Gateway | External music service integrations |
| Audio Intelligence | Audio processing and feature analysis |
| Social Engine | Friends, sharing and collaborative experiences |
| Analytics | Listening statistics and activity insights |
| Appearance Engine | Themes, moods and visual preferences |
| Administration | Platform management and content moderation |
| Performance Engine | Adaptive visual performance management |

---

## Project Structure

```text
SONIQ-AI/
│
├── app.py
├── advanced.py
├── catalogue.py
├── expansion.py
├── intelligence.py
├── mood.py
├── portals.py
├── social.py
├── themes.py
├── theme_data.py
├── seed.py
│
├── backend/
│   └── providers/
│
├── soniq/
├── config/
├── static/
├── demo/
├── tests/
├── docs/
├── theme_migrations/
│
├── requirements.txt
├── requirements-audio.txt
├── requirements-camera.txt
├── requirements-dev.txt
├── package.json
├── pytest.ini
├── .env.example
├── .gitignore
│
├── START_WINDOWS.bat
├── RUN_TESTS_WINDOWS.bat
└── README.md
```

The application generates local data and uploaded media during operation. These private runtime files should not be committed to the repository.

---

## Getting Started

### Prerequisites

Before installing SONIQ AI, ensure the following are available:

- Python 3.11 recommended.
- Git.
- A modern web browser.
- Node.js and npm for frontend development and browser testing.
- Internet access for external music providers.
- Optional YouTube Data API v3 key.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/SONIQ-AI.git
cd SONIQ-AI
```

Replace `YOUR_USERNAME` with the repository owner's GitHub username.

### Step 2 — Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 3 — Activate the Environment

Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 4 — Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

Optional audio intelligence dependencies:

```powershell
python -m pip install -r requirements-audio.txt
```

Optional development and testing dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

### Step 5 — Launch SONIQ AI

```powershell
.\START_WINDOWS.bat
```

Alternatively, start the local FastAPI application directly:

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

---

## Application Access

Once the application is running locally on port 8000, use the following addresses:

| Portal | URL |
|--------|-----|
| Home | http://127.0.0.1:8000/ |
| Listener Portal | http://127.0.0.1:8000/app |
| User Login | http://127.0.0.1:8000/app#login |
| Registration | http://127.0.0.1:8000/app#signup |
| Admin Login | http://127.0.0.1:8000/admin/login |
| Artist Portal | http://127.0.0.1:8000/artist |
| API Documentation | http://127.0.0.1:8000/docs |
| Health Endpoint | http://127.0.0.1:8000/api/health |

API documentation availability depends on the application configuration.

---

## YouTube API Configuration

SONIQ AI supports YouTube music discovery through the YouTube Data API v3.

### Generate an API Key

1. Visit Google Cloud Console:

   https://console.cloud.google.com/

2. Create or select a Google Cloud project.
3. Enable YouTube Data API v3.
4. Open APIs & Services → Credentials.
5. Create an API key.
6. Restrict the key to YouTube Data API v3.

### Configure the API Key

Using PowerShell:

```powershell
$env:SONIQ_YOUTUBE_API_KEY = Read-Host "YouTube Data API key" -MaskInput
```

Enter the generated API key and launch the application:

```powershell
.\START_WINDOWS.bat
```

The `-MaskInput` option requires a compatible PowerShell version.

Never expose API keys in source code, screenshots, documentation or public repositories.

YouTube integration uses authorized embedded playback rather than downloading or extracting copyrighted audio.

---

## Environment Configuration

SONIQ AI uses environment variables for sensitive credentials and application configuration.

| Variable | Description |
|----------|-------------|
| `SONIQ_YOUTUBE_API_KEY` | YouTube Data API key |
| `SONIQ_JAMENDO_CLIENT_ID` | Optional Jamendo client ID |
| `SONIQ_ADMIN_EMAIL` | Administrator email configuration |
| `SONIQ_ADMIN_PASSWORD` | Administrator password configuration |
| `SONIQ_DATA` | Application data directory |
| `SONIQ_OLLAMA_MODEL` | Optional local AI model |
| `SONIQ_HTTPS` | HTTPS-related configuration |
| `SONIQ_MAX_UPLOAD_BYTES` | Maximum permitted upload size |
| `SONIQ_MAX_DURATION` | Maximum permitted audio duration |
| `SONIQ_QUOTA_BYTES` | User storage quota |
| `SONIQ_UPLOADS_PER_HOUR` | Upload rate limit |

Refer to `.env.example` and the application documentation for configuration details.

Environment variables should be configured securely in the runtime environment. The example file is a configuration reference and may not be loaded automatically.

---

## Database Management

SONIQ AI uses SQLite as its primary local database solution.

The database supports information related to:

- User accounts and preferences.
- Authentication sessions.
- Music tracks and metadata.
- Artists and albums.
- Language and genre categories.
- Playlists and favourites.
- Listening history.
- Social relationships.
- Notifications.
- Appearance preferences.
- Administrative activities.

SQLAlchemy and migration tooling provide foundations for structured database management and future database expansion.

Full PostgreSQL compatibility requires further implementation and verification.

---

## Security and Privacy

Security is an essential part of SONIQ AI's architecture.

### Implemented Security Practices

- Argon2 password hashing.
- Role-based authorization.
- Protected administrative endpoints.
- Authentication session management.
- Input validation.
- File upload validation.
- Upload quotas and rate controls.
- Environment-based credential configuration.
- Administrative activity records.
- Account privacy controls.
- Secure handling of external provider references.

### Repository Security

The following must never be committed to GitHub:

```text
.env
API keys
Private credentials
Database files
User-uploaded music
Virtual environments
node_modules
Private backups
Sensitive logs
```

SONIQ AI is intended primarily for local development and evaluation. Internet-facing deployment requires additional security, infrastructure and operational review.

---

## Testing and Quality Assurance

SONIQ AI incorporates automated testing to evaluate application functionality, reliability and interface behaviour.

| Testing Area | Tools and Approach |
|--------------|-------------------|
| Backend Testing | Pytest |
| API Testing | Automated endpoint checks |
| Frontend Testing | JavaScript regression tests |
| Browser Testing | Playwright |
| Accessibility | axe-core |
| Responsive Layouts | Multiple viewport configurations |
| Security | Dependency audits and authorization tests |
| Performance | Browser animation and rendering checks |
| Installation | Isolated environment validation |

### Run Backend Tests

```powershell
python -m pytest -m "not live" --tb=short
```

### Run Frontend Tests

Install the development packages:

```powershell
npm ci
```

Refer to `package.json` for available JavaScript test scripts.

### Browser Testing

```powershell
python -m playwright install chromium
```

Browser regression tests are available within the `tests/` directory.

### Dependency Verification

```powershell
python -m pip check
npm audit
```

The project maintains testing documentation and known limitations. Test outcomes may differ depending on the installed version, optional dependencies, hardware and external provider availability.

---

## Performance and Accessibility

SONIQ AI incorporates several performance-oriented and accessibility-conscious design practices.

- Responsive interface layouts.
- Adaptive animation performance.
- Reduced-motion support.
- Automatic low-performance mode.
- Theme-based contrast evaluation.
- Keyboard-oriented controls.
- Accessible form labels.
- Screen-reader-oriented interface improvements.
- Right-to-left layout foundations.
- Mobile-friendly navigation.

Automated accessibility checks assist development but do not establish complete WCAG compliance.

---

## Engineering Highlights

SONIQ AI demonstrates practical experience in:

- Full-stack web application development.
- RESTful API design and integration.
- Recommendation system development.
- Audio processing and numerical computing.
- Database architecture.
- Authentication and authorization.
- Modular software design.
- Third-party API integration.
- Automated regression testing.
- Responsive UI/UX development.
- Dependency security auditing.
- Version control and release management.
- Technical documentation.

---

## Future Roadmap

Potential areas for future development include:

- Scalable cloud deployment.
- Expanded recommendation models.
- Improved contextual music intelligence.
- Fully verified PostgreSQL integration.
- Progressive Web Application support.
- Expanded artist analytics.
- Additional authorized music providers.
- Advanced accessibility improvements.
- Expanded device integrations.
- Continuous integration and deployment pipelines.
- Broader automated end-to-end testing.
- Improved cross-device listening experiences.

These items represent planned or potential improvements rather than completed functionality.

---

## Known Limitations

- External music availability depends on provider APIs and regional restrictions.
- YouTube playback is subject to YouTube's embedded player policies.
- iTunes integration provides promotional previews rather than unrestricted full-length audio.
- Deezer availability may vary, with fallback mechanisms used where applicable.
- Optional AI, camera and audio integrations require additional configuration.
- Full accessibility compliance has not been established.
- Large-scale production deployment has not been comprehensively validated.

---

## Music Licensing and Responsible Usage

SONIQ AI is developed as an educational and software engineering project.

The platform supports authorized music uploads, licensed content, promotional previews and supported external provider playback.

SONIQ AI does not grant ownership of third-party music, artwork or copyrighted content.

Users and administrators are responsible for ensuring that uploaded content is legally authorized for its intended use.

Third-party services remain subject to their respective terms of service, API policies and licensing requirements.

SONIQ AI is an independent project and is not affiliated with Spotify, YouTube, Apple Music, Deezer or Jamendo.

---

## Contributing

Contributions, technical feedback and improvement suggestions are welcome.

Recommended contribution workflow:

1. Fork the repository.
2. Create a dedicated feature branch.
3. Implement and test your changes.
4. Commit changes with descriptive messages.
5. Submit a pull request for review.

Contributions should preserve existing functionality, security practices and coding standards.

---

## Developer

**SONIQ AI — Independent Full-Stack Project**

Developed with a focus on artificial intelligence, software engineering, intelligent music discovery, security and modern web application development.

Areas demonstrated:

- Artificial Intelligence
- Full-Stack Development
- Python Development
- API Engineering
- Database Management
- Audio Intelligence
- UI/UX Development
- Software Testing
- Secure Application Development

---

## Acknowledgements

SONIQ AI makes use of open-source technologies and external developer platforms, including:

- Python
- FastAPI
- Tailwind CSS
- SQLite
- SQLAlchemy
- NumPy
- Librosa
- Playwright
- YouTube Data API
- iTunes Search API
- Deezer API
- Jamendo API

---

## License

A project license should be selected and added to the repository before redistribution.

Third-party libraries, music, artwork and external services remain subject to their respective licenses and terms.

---

<div align="center">

# SONIQ AI

### Music. Intelligence. Personalization.

**Discover beyond boundaries. Listen beyond expectations.**

Built with passion for technology, intelligence and music.

⭐ If you find this project interesting, consider starring the repository.

</div>
