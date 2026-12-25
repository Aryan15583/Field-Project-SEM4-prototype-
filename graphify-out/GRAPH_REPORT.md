# Graph Report - codeingo  (2026-12-24)

## Corpus Check
- 350 files · ~384,589 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 7, .dot 5, .example 1)

## Summary
- 2301 nodes · 6587 edges · 117 communities (83 shown, 34 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 450 edges (avg confidence: 0.92)
- Token cost: 323,425 input · 0 output

## Community Hubs (Navigation)
- Git Simulator Runner
- Learning Test Suite
- Backend App Core
- Course Progress Model
- Passkey Sign-in
- Codi Mascot & Waking
- Code Grading & Runner
- Catalog, Hints & Runner Tests
- Security Middleware
- Lesson Flow API
- Frontend Package & E2E
- Auth Router
- Friends & Leagues
- Lesson & Quiz Screens
- Gmail Sender Tests
- Gmail OAuth Sender
- Admin API
- Report: Platform & Survey
- Report Builder (Sem 4)
- Email Code Tests
- Report: Design Choices
- JS/TS & DSA Lessons
- Weekly Contests
- CI Workflow
- Mailer & Settings
- Users, Roles & Export
- SQL Lessons
- Report Builder (Sem 3)
- App Shell & Guards
- 2-Step Verification
- Shared UI & Admin Screen
- Session Tokens
- Exercise Widgets
- Streak Reminders
- Contest & Practice Screens
- Spaced Repetition
- Report Doc Helpers
- Profile & Passkeys UI
- API Client & Auth State
- C++ & Python Lessons
- Read-Aloud Speech
- Landing Page Motion
- Certificates & Logo
- Render Deployment
- Piston Runner Service
- Java Lessons
- Curriculum Validator
- Learning Path Screen
- HTML & CSS Lessons
- Report Charts
- Report Tables (Ch 4)
- Daily & Stats Screens
- Uptime Pinger
- Report Front Matter
- C Lessons
- Compose: API Service
- Compose: Runner Service
- Lockout Recovery Docs
- Compose: Database
- Report Data Scripts
- Git Lessons
- Compose: Networks
- Leaderboard Screen
- Sign-in Email Docs
- Code Execution Docs
- Legal Pages
- Course Starter Units
- Account Deletion
- Local Hint Engine
- Compose: Edge Proxy
- Rate Limit Store
- Hosting & Proxy Docs
- Compose: Caddy
- Database Engine Setup
- Compose: Web Service
- Report Chapter 4
- Brand Check Findings
- Platform Overview Docs
- Curriculum Loader
- Curriculum Docs
- Compose: Env Vars
- Speed & Wake-up Docs
- Compose: Redis
- Report DB Screenshots
- Report: Gap Analysis
- JS Path Aliases
- Report: Data Model
- Next.js Config
- Service Worker
- Token Security Docs
- Agent Rules Docs
- AI Tutor Docs
- Google Sign-in Docs
- PWA (Report)
- Chapter Tests Feature
- Exercise Types Feature
- Friend Codes Feature
- Progress Dashboard
- Spaced Practice Feature
- Weekly Contests Feature
- CSP Nonce

## God Nodes (most connected - your core abstractions)
1. `User` - 147 edges
2. `get_settings()` - 114 edges
3. `enroll()` - 81 edges
4. `Exercise` - 74 edges
5. `t()` - 68 edges
6. `api()` - 62 edges
7. `run()` - 59 edges
8. `mcq()` - 48 edges
9. `lesson()` - 48 edges
10. `Icon()` - 48 edges

## Surprising Connections (you probably didn't know these)
- `Piston sandbox server runner (Java/C/C++)` --semantically_similar_to--> `Code runner service (runner/, Java/C/C++)`  [INFERRED] [semantically similar]
  README.md → deploy/RUNNER.md
- `Runner program isolation (nobody user, limits, network isolation)` --semantically_similar_to--> `Browser runner sandboxing (worker CSP, sandboxed iframe)`  [INFERRED] [semantically similar]
  deploy/RUNNER.md → SECURITY.md
- `_execute()` --indirect_call--> `err()`  [INFERRED]
  runner/app.py → backend/scripts/validate_curriculum.py
- `TOTP with replay protection, secrets encrypted (Fernet)` --shares_data_with--> `ENCRYPTION_KEY (Fernet key for authenticator secrets)`  [INFERRED]
  SECURITY.md → deploy/VERCEL.md
- `API never executes learner code` --rationale_for--> `Code runner service (runner/, Java/C/C++)`  [INFERRED]
  SECURITY.md → deploy/RUNNER.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Two-factor sign-in flow (Google OIDC + emailed code / TOTP / passkey / recovery)** — security_oidc_pkce, security_emailed_codes, security_totp, security_passkeys_webauthn, security_recovery_codes, security_mfa_lockout [EXTRACTED 1.00]
- **Sign-in email delivery options (Gmail SMTP, Brevo HTTPS, Gmail API)** — deploy_email_gmail_smtp, deploy_email_brevo_https, deploy_gmail_gmail_api_sending, deploy_gmail_admin_email_check [EXTRACTED 1.00]
- **Learner code execution model (browser workers, Git sim, remote runner, pattern fallback, server grading)** — readme_browser_code_runners, readme_git_simulator, deploy_runner_code_runner_service, deploy_runner_pattern_check_fallback, readme_server_side_grading, security_no_rce [INFERRED 0.85]
- **Codeingo layered security design** — docs_project_report_codeingo_field_project_report_mandatory_2_step_verification, docs_project_report_codeingo_field_project_report_csrf_double_submit, docs_project_report_codeingo_field_project_report_per_request_csp_nonce, docs_project_report_codeingo_field_project_report_redis_rate_limiting, docs_project_report_codeingo_field_project_report_cookie_sessions_refresh_rotation, docs_project_report_codeingo_field_project_report_hidden_admin_panel, docs_project_report_codeingo_field_project_report_audit_log [EXTRACTED 1.00]
- **Answer grading flow (run in browser, grade on server, reward)** — docs_project_report_codeingo_field_project_report_in_browser_code_runners, docs_project_report_codeingo_field_project_report_server_side_grading, docs_project_report_codeingo_field_project_report_spaced_repetition_leitner, docs_project_report_codeingo_field_project_report_gamification, docs_project_report_codeingo_field_project_report_public_certificates [EXTRACTED 1.00]
- **Survey findings mapped to features** — docs_project_report_codeingo_field_project_report_requirement_survey, docs_project_report_codeingo_field_project_report_gamification, docs_project_report_codeingo_field_project_report_carry_forward_projects, docs_project_report_codeingo_field_project_report_friends_and_leagues, docs_project_report_codeingo_field_project_report_weekly_contests, docs_project_report_codeingo_field_project_report_streak_reminder_emails [EXTRACTED 1.00]
- **Front-end stack (Next.js, React, Tailwind, PWA)** — docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_nextjs, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_react, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_tailwind, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_pwa [EXTRACTED 1.00]
- **Back-end stack (Python, FastAPI, SQLAlchemy, PostgreSQL/SQLite)** — docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_python, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_fastapi, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_sqlalchemy, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_postgres_sqlite [EXTRACTED 1.00]
- **Three sub-problems of beginner dropout** — docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_guidance_problem, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_practice_problem, docs_project_report_sem3_aryan_sawant_codeingo_field_project_report_motivation_problem [EXTRACTED 1.00]

## Communities (117 total, 34 thin omitted)

### Community 0 - "Git Simulator Runner"
Cohesion: 0.05
Nodes (40): fnv(), GitError, hashId(), lineDiff(), Repo, runGitProgram(), sameMap(), sortedKeys() (+32 more)

### Community 1 - "Learning Test Suite"
Cohesion: 0.07
Nodes (69): Base, AppMeta, Exercise, LessonAttempt, PracticeAttempt, public_exercise(), grade(), client() (+61 more)

### Community 2 - "Backend App Core"
Cohesion: 0.09
Nodes (12): ensure_columns(), get_db(), lifespan(), utcnow(), XpEvent, auth_limit(), get_current_user(), require_admin() (+4 more)

### Community 3 - "Course Progress Model"
Cohesion: 0.07
Nodes (42): Certificate, Course, Lesson, TestAttempt, Unit, UserLesson, UserTest, _attempt() (+34 more)

### Community 4 - "Passkey Sign-in"
Cohesion: 0.07
Nodes (29): Passkey, WebAuthnChallenge, list_passkeys(), login(), login_options(), LoginIn, register(), register_options() (+21 more)

### Community 5 - "Codi Mascot & Waking"
Cohesion: 0.05
Nodes (50): metadata, nunito, RootLayout(), viewport, metadata, Page(), Providers(), BODY_MOTION (+42 more)

### Community 6 - "Code Grading & Runner"
Cohesion: 0.06
Nodes (31): configured(), _run_own_runner(), run_tests(), RunnerUnavailable, warm(), ping(), _compare_text(), _edit_distance() (+23 more)

### Community 7 - "Catalog, Hints & Runner Tests"
Cohesion: 0.06
Nodes (27): get_hint(), HintIn, _in_open_test(), status(), configured(), hint(), by_slug(), course_of_lesson() (+19 more)

### Community 8 - "Security Middleware"
Cohesion: 0.05
Nodes (19): create_app(), BodySizeLimitMiddleware, limited_receive(), _BodyTooLarge, CSRFMiddleware, GlobalRateLimitMiddleware, _same_origin(), SecurityHeadersMiddleware (+11 more)

### Community 9 - "Lesson Flow API"
Cohesion: 0.09
Nodes (32): DailyChallengeClaim, answer(), answer(), AnswerIn, complete(), _completed_ids(), course_path(), daily() (+24 more)

### Community 10 - "Frontend Package & E2E"
Cohesion: 0.06
Nodes (43): signInFromCodePage(), emailedCode(), signIn(), uniqueEmail(), dependencies, lenis@^1.3.27, motion@^13.4.6, next@^16.3.7 (+35 more)

### Community 11 - "Auth Router"
Cohesion: 0.13
Nodes (30): auth_config(), CodeIn, csrf(), dev_login(), DevLoginIn, google_callback(), logout(), logout_all() (+22 more)

### Community 12 - "Friends & Leagues"
Cohesion: 0.07
Nodes (21): follow(), FollowIn, friends(), lookup(), _target(), unfollow(), unsubscribe(), leaderboard() (+13 more)

### Community 13 - "Lesson & Quiz Screens"
Cohesion: 0.13
Nodes (35): Confetti(), initialValue(), isAnswered(), EASE, mmss(), QuizMessage(), QuizRunner(), QuizSkeleton() (+27 more)

### Community 14 - "Gmail Sender Tests"
Cohesion: 0.09
Nodes (22): Settings, test_production_requires_smtp(), _begin(), _connect_directly(), _fake_google(), _fake_http(), gmail_env(), _owner() (+14 more)

### Community 15 - "Gmail OAuth Sender"
Cohesion: 0.08
Nodes (18): GmailSender, callback(), disconnect(), _redirect(), status(), _access_token(), connected(), disconnect() (+10 more)

### Community 16 - "Admin API"
Cohesion: 0.13
Nodes (24): ActiveIn, _apply_exercises(), audit_log(), _check_run(), CourseIn, create_course(), create_lesson(), create_unit() (+16 more)

### Community 17 - "Report: Platform & Survey"
Cohesion: 0.09
Nodes (37): Hidden Admin Area, Aryan Sawant (author), Certificate, Chapter Tests and Section Projects, Codeingo Platform, Table 2.3.1 Comparative Study of Technologies, Conceptual Model of Codeingo (Fig. 3.4.1), Duolingo (inspiration) (+29 more)

### Community 18 - "Report Builder (Sem 4)"
Cohesion: 0.07
Nodes (30): A4, body1, body2, certs, doc, fs, lists, margin (+22 more)

### Community 19 - "Email Code Tests"
Cohesion: 0.10
Nodes (25): _code_email_html(), MailError, test_learner_sign_in_error_does_not_leak_the_provider_reason(), refuse(), _age_last_send(), _code(), _enroll_by_email(), _login() (+17 more)

### Community 20 - "Report: Design Choices"
Cohesion: 0.06
Nodes (27): ADMIN_EMAILS owner accounts, Security audit log, 95 pytest back-end tests on SQLite and PostgreSQL 16, Three-step carry-forward section projects (30), Chapter tests (6/8) and readiness jump-ahead tests (12/15), Codi optional AI hint tutor, CSRF double-submit token + Origin check, Curriculum validation by executing 492 reference solutions (+19 more)

### Community 21 - "JS/TS & DSA Lessons"
Cohesion: 0.10
Nodes (11): pr(), pr(), lesson(), t(), call(), js(), log(), js() (+3 more)

### Community 22 - "Weekly Contests"
Cohesion: 0.15
Nodes (19): Contest, ContestEntry, answer(), _contest(), enter(), _entry(), finish(), leaderboard() (+11 more)

### Community 23 - "CI Workflow"
Cohesion: 0.08
Nodes (35): defaults, runs-on, steps, runs-on, steps, run, runs-on, steps (+27 more)

### Community 24 - "Mailer & Settings"
Cohesion: 0.10
Nodes (18): get_settings(), _mail_hint(), send_test_email(), google_login(), connect(), authorization_url(), authorization_url(), brand_html() (+10 more)

### Community 25 - "Users, Roles & Export"
Cohesion: 0.11
Nodes (23): AuditLog, Follow, User, UserBadge, export(), _iso(), _owner(), future_code() (+15 more)

### Community 26 - "SQL Lessons"
Cohesion: 0.12
Nodes (5): project(), run(), _fmt(), q(), rows_of()

### Community 27 - "Report Builder (Sem 3)"
Cohesion: 0.11
Nodes (30): body(), bodyParts, certs, ch1(), ch2(), ch3(), ch4(), chapter() (+22 more)

### Community 28 - "App Shell & Guards"
Cohesion: 0.11
Nodes (22): metadata, Page(), AppLayout(), metadata, Page(), metadata, NotFound(), metadata (+14 more)

### Community 29 - "2-Step Verification"
Cohesion: 0.12
Nodes (17): RecoveryCode, _send_email_code(), _clean(), decrypt(), _email_code_hash(), email_code_resend_in(), EmailCodeThrottled, encrypt() (+9 more)

### Community 30 - "Shared UI & Admin Screen"
Cohesion: 0.18
Nodes (27): metadata, Page(), metadata, Page(), ErrorNote(), Spinner(), api(), Admin() (+19 more)

### Community 31 - "Session Tokens"
Cohesion: 0.14
Nodes (18): new_id(), RefreshToken, _cookie_kwargs(), create_access_token(), create_mfa_token(), decode(), _encode(), issue_refresh_token() (+10 more)

### Community 32 - "Exercise Widgets"
Cohesion: 0.13
Nodes (27): Code(), Exercise(), Fill(), Mcq(), Order(), resultClass(), TILE_SPRING, TITLES (+19 more)

### Community 33 - "Streak Reminders"
Cohesion: 0.12
Nodes (17): _claim(), due(), _message(), run_once(), unsubscribe_query(), unsubscribe_token(), valid_token(), outbox() (+9 more)

### Community 34 - "Contest & Practice Screens"
Cohesion: 0.12
Nodes (20): metadata, Page(), metadata, Page(), metadata, Page(), courseTint(), nameTint() (+12 more)

### Community 35 - "Spaced Repetition"
Cohesion: 0.13
Nodes (13): ReviewItem, _attempt(), _course_id(), overview(), start(), StartIn, summary(), _aware() (+5 more)

### Community 36 - "Report Doc Helpers"
Cohesion: 0.11
Nodes (23): asRuns(), border, borders, bullet(), captionFigure(), cell(), chapter(), D (+15 more)

### Community 37 - "Profile & Passkeys UI"
Cohesion: 0.15
Nodes (22): metadata, Page(), InstallButton(), audio(), setSoundEnabled(), soundEnabled(), vibrate(), usePwa() (+14 more)

### Community 38 - "API Client & Auth State"
Cohesion: 0.16
Nodes (20): ApiError, clearCache(), csrfToken(), ensureCsrf(), memo, NO_REFRESH, refreshSession(), AuthContext (+12 more)

### Community 39 - "C++ & Python Lessons"
Cohesion: 0.17
Nodes (4): prog(), code(), course(), fill()

### Community 40 - "Read-Aloud Speech"
Cohesion: 0.20
Nodes (20): ListenBar(), SpeakButton(), autoReadOn(), pickVoice(), RATES, read(), setAutoRead(), speechSupported() (+12 more)

### Community 41 - "Landing Page Motion"
Cohesion: 0.19
Nodes (16): Page(), Parallax(), PREMIUM_EASE, Reveal(), ScrollProgress(), Word(), Words(), SmoothScroll() (+8 more)

### Community 42 - "Certificates & Logo"
Cohesion: 0.14
Nodes (16): metadata, Page(), metadata, Page(), COURSE_TINTS, Logo(), LOGO_ANTENNA, LOGO_FACE (+8 more)

### Community 43 - "Render Deployment"
Cohesion: 0.10
Nodes (19): fromService, generateValue, key, sync, value, name, property, type (+11 more)

### Community 44 - "Piston Runner Service"
Cohesion: 0.14
Nodes (9): _check_key(), _execute(), health(), _limits(), _probe_network_isolation(), run(), _run(), RunIn (+1 more)

### Community 45 - "Java Lessons"
Cohesion: 0.19
Nodes (6): section(), prog(), scan(), prog(), scan(), _lb()

### Community 46 - "Curriculum Validator"
Cohesion: 0.23
Nodes (10): curriculum_digest(), as_model(), check_run_patterns(), check_static(), compare(), err(), main(), run_compiled() (+2 more)

### Community 47 - "Learning Path Screen"
Cohesion: 0.22
Nodes (16): metadata, Page(), Icon(), IconTile(), cached(), groupSections(), Learn(), LessonNode() (+8 more)

### Community 48 - "HTML & CSS Lessons"
Cohesion: 0.26
Nodes (6): unit(), page(), starter_with(), styled(), page(), styled()

### Community 49 - "Report Charts"
Cohesion: 0.21
Nodes (7): count(), donut(), hbar(), count(), donut(), hbar(), plat()

### Community 50 - "Report Tables (Ch 4)"
Cohesion: 0.36
Nodes (16): ch1(), ch2(), ch3(), ch4(), dataTables(), ch5Testing(), annexes(), ch6() (+8 more)

### Community 51 - "Daily & Stats Screens"
Cohesion: 0.21
Nodes (12): metadata, Page(), metadata, Page(), PageTitle(), chartColors(), Daily(), BADGE_TINTS (+4 more)

### Community 52 - "Uptime Pinger"
Cohesion: 0.12
Nodes (15): URL, jobs, ping, name, on, schedule, workflow_dispatch, permissions (+7 more)

### Community 53 - "Report Front Matter"
Cohesion: 0.28
Nodes (14): certificates(), college(), cover(), declarationPages(), dotted(), listings(), preface(), blank() (+6 more)

### Community 55 - "Compose: API Service"
Cohesion: 0.14
Nodes (14): build, cap_drop, depends_on, env_file, networks, read_only, restart, security_opt (+6 more)

### Community 56 - "Compose: Runner Service"
Cohesion: 0.14
Nodes (14): PISTON_COMPILE_TIMEOUT, PISTON_DISABLE_NETWORKING, PISTON_MAX_PROCESS_COUNT, PISTON_OUTPUT_MAX_SIZE, PISTON_RUN_TIMEOUT, environment, image, networks (+6 more)

### Community 57 - "Lockout Recovery Docs"
Cohesion: 0.17
Nodes (13): Backend dependencies (FastAPI, SQLAlchemy, psycopg, pyjwt, pyotp, webauthn, redis, regex...), Backend dev dependencies (pytest, bandit, pip-audit), Admin -> Email check (Connect Gmail, send test email), Locked out recovery guide (email never arrives), Reset 2-step via Neon SQL (UPDATE users mfa_enabled=false), Neon PostgreSQL (DATABASE_URL), Mandatory 2-step verification (email code or TOTP), Passkeys (WebAuthn) (+5 more)

### Community 58 - "Compose: Database"
Cohesion: 0.15
Nodes (13): environment, healthcheck, image, networks, restart, volumes, POSTGRES_DB, POSTGRES_PASSWORD (+5 more)

### Community 59 - "Report Data Scripts"
Cohesion: 0.20
Nodes (3): main(), js_block(), py_func()

### Community 61 - "Compose: Networks"
Cohesion: 0.17
Nodes (11): internal, networks, edge, egress, internal, services, volumes, caddy_config (+3 more)

### Community 62 - "Leaderboard Screen"
Cohesion: 0.30
Nodes (10): metadata, Page(), Avatar(), Board(), Friends(), InviteCard(), Leaderboard(), MEDALS (+2 more)

### Community 63 - "Sign-in Email Docs"
Cohesion: 0.18
Nodes (9): Brevo HTTPS email API (BREVO_API_KEY, MAIL_FROM), Email setup for sign-in codes (SMTP / Brevo), Gmail SMTP with app password, Encrypted Gmail refresh token (ENCRYPTION_KEY), Sending sign-in emails through Gmail API (gmail.send scope), ENCRYPTION_KEY (Fernet key for authenticator secrets), Hidden admin panel (ADMIN_EMAILS owners), Emailed one-time codes (HMAC-stored, 10 min, throttled) (+1 more)

### Community 64 - "Code Execution Docs"
Cohesion: 0.20
Nodes (9): Code runner service (runner/, Java/C/C++), Pattern-check fallback when runner unavailable, Runner program isolation (nobody user, limits, network isolation), RUNNER_KEY / CODE_RUNNER_KEY shared key, Browser code runners (Web Workers: Pyodide, JS, sql.js, HTML/CSS), Piston sandbox server runner (Java/C/C++), Runner dependencies (FastAPI, uvicorn), Answer tampering / cheating controls (+1 more)

### Community 65 - "Legal Pages"
Cohesion: 0.33
Nodes (8): metadata, Page(), metadata, Page(), Contact(), Page(), Privacy(), Terms()

### Community 66 - "Course Starter Units"
Cohesion: 0.22
Nodes (3): start_unit(), page(), styled()

### Community 67 - "Account Deletion"
Cohesion: 0.24
Nodes (3): delete_account(), DeleteIn, send_confirm_code()

### Community 68 - "Local Hint Engine"
Cohesion: 0.33
Nodes (4): _constructs(), _first_sentence(), local_hint(), _pick()

### Community 69 - "Compose: Edge Proxy"
Cohesion: 0.20
Nodes (10): cap_drop, depends_on, image, networks, read_only, restart, security_opt, tmpfs (+2 more)

### Community 70 - "Rate Limit Store"
Cohesion: 0.22
Nodes (3): _MemoryStore, _RedisStore, store()

### Community 71 - "Hosting & Proxy Docs"
Cohesion: 0.22
Nodes (9): Forged X-Forwarded-For rate-limit bypass, PROXY_SECRET (trusted X-Forwarded-For), Vercel forwards /api to API_ORIGIN (single-site cookies/CSRF), Free hosting: Vercel + Render + Neon, Render Blueprint (render.yaml) API + Key Value Redis, Dev sign in (DEV_LOGIN_ENABLED), Streak reminder emails with one-click unsubscribe, CSRF protection (SameSite + double-submit token + Origin check) (+1 more)

### Community 72 - "Compose: Caddy"
Cohesion: 0.22
Nodes (9): depends_on, environment, image, networks, ports, restart, volumes, DOMAIN (+1 more)

### Community 73 - "Database Engine Setup"
Cohesion: 0.25
Nodes (4): _drop_param(), _is_pooled(), _make_engine(), normalise_url()

### Community 74 - "Compose: Web Service"
Cohesion: 0.25
Nodes (8): web, build, cap_drop, networks, read_only, restart, security_opt, tmpfs

### Community 75 - "Report Chapter 4"
Cohesion: 0.25
Nodes (7): ch4Report(), D, fs, ORDER, schema, TITLE, TYPE()

### Community 76 - "Brand Check Findings"
Cohesion: 0.29
Nodes (7): PWA offline page (You're offline), Codi pixel-art mascot, Installable app (PWA) with offline page, Codeingo brand check (vs Duolingo), Light theme WCAG AA contrast fixes (gold-ink, flame-ink, primary #1A64DB), Duolingo (comparison target), Rename candidates (Bytepath, Looplet, Runwise, Stepcode, Pocketbyte)

### Community 77 - "Platform Overview Docs"
Cohesion: 0.29
Nodes (8): Codeingo (gamified coding-learning platform), Docker Compose stack (caddy -> nginx -> Next.js/FastAPI -> postgres/redis), Gamification (XP, streaks, hearts, badges, league), Roadmap (interview prep, collaborative coding, WebSocket contests, recommendations), sweep.py Duolingo-trace sweep, Container hardening (non-root, read-only, caps dropped, internal network), Layered DoS defence (CDN, Caddy, nginx, FastAPI, DB), Codeingo security design (threat model)

### Community 79 - "Curriculum Docs"
Cohesion: 0.29
Nodes (7): Curriculum fingerprint skips start-up lesson re-check, Course certificates with public verify page, Curriculum (10 courses, Beginner/Intermediate/Advanced), Curriculum sync into DB at start-up (seed.py), In-memory Git simulator (git-sim.mjs), Section build projects, validate_curriculum.py (runs every reference solution)

### Community 80 - "Compose: Env Vars"
Cohesion: 0.29
Nodes (7): environment, ALLOWED_HOSTS, DATABASE_URL, ENV, GOOGLE_REDIRECT_URI, PUBLIC_URL, REDIS_URL

### Community 81 - "Speed & Wake-up Docs"
Cohesion: 0.33
Nodes (4): ALLOW_NO_REDIS in-memory rate limits (single instance), Keeping the API awake (UptimeRobot + Uptime monitor workflow), Per-course lazy loading (server tree cache, browser background prefetch), Making Codeingo respond in about a second

### Community 82 - "Compose: Redis"
Cohesion: 0.40
Nodes (5): command, image, networks, restart, redis

### Community 84 - "Report: Gap Analysis"
Cohesion: 0.50
Nodes (4): Codeingo Field Project Report, Codeingo (gamified secure coding-learning platform), Duolingo-style learning model (inspiration), Existing systems gap analysis (Codecademy, freeCodeCamp, Scratch, LeetCode, videos)

### Community 85 - "JS Path Aliases"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

### Community 89 - "Token Security Docs"
Cohesion: 0.67
Nodes (3): HS256 JWT access token (15 min, typ checked), Rotating refresh tokens with reuse/theft detection, token_version (log out of all devices)

## Ambiguous Edges - Review These
- `PWA offline page (You're offline)` → `Light theme WCAG AA contrast fixes (gold-ink, flame-ink, primary #1A64DB)`  [AMBIGUOUS]
  frontend/public/offline.html · relation: conceptually_related_to

## Knowledge Gaps
- **62 isolated node(s):** `Sign in with Google (OIDC + PKCE)`, `Passkeys (WebAuthn)`, `Installable app (PWA) with offline page`, `Piston sandbox server runner (Java/C/C++)`, `In-memory Git simulator (git-sim.mjs)` (+57 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 756 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **34 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `Users, Roles & Export` to `Learning Test Suite`, `Backend App Core`, `Course Progress Model`, `Passkey Sign-in`, `Catalog, Hints & Runner Tests`, `Lesson Flow API`, `Auth Router`, `Friends & Leagues`, `Gmail Sender Tests`, `Gmail OAuth Sender`, `Admin API`, `Email Code Tests`, `Weekly Contests`, `Mailer & Settings`, `2-Step Verification`, `Session Tokens`, `Streak Reminders`, `Spaced Repetition`?**
  _High betweenness centrality (0.079) - this node is a cross-community bridge._
- **Are the 106 inferred relationships involving `User` (e.g. with `set_active()` and `set_role()`) actually correct?**
  _`User` has 106 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Sign in with Google (OIDC + PKCE)`, `Passkeys (WebAuthn)`, `Installable app (PWA) with offline page` to the rest of the system?**
  _62 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Git Simulator Runner` be split into smaller, more focused modules?**
  _Cohesion score 0.051096491228070175 - nodes in this community are weakly interconnected._
- **Why does `get_settings()` connect `Mailer & Settings` to `Backend App Core`, `Passkey Sign-in`, `Code Grading & Runner`, `Catalog, Hints & Runner Tests`, `Security Middleware`, `Lesson Flow API`, `Auth Router`, `Gmail Sender Tests`, `Gmail OAuth Sender`, `Admin API`, `Email Code Tests`, `Users, Roles & Export`, `2-Step Verification`, `Session Tokens`, `Streak Reminders`, `Report Data Scripts`, `Rate Limit Store`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `get_settings()` (e.g. with `.is_production()` and `.validate_for_production()`) actually correct?**
  _`get_settings()` has 2 INFERRED edges - model-reasoned connections that need verification._

### Low-confidence Hints
_AMBIGUOUS edges — the extractor was unsure. Verify before acting on these._

- **What is the exact relationship between `PWA offline page (You're offline)` and `Light theme WCAG AA contrast fixes (gold-ink, flame-ink, primary #1A64DB)`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._