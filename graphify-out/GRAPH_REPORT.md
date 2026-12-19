# Graph Report - Field-Project-SEM4-prototype-  (2026-12-19)

## Corpus Check
- 252 files · ~360,162 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 8, .dot 5, .example 1)

## Summary
- 2128 nodes · 6386 edges · 106 communities (78 shown, 28 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 420 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2fc32247`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Repo
- auth.py
- Codi.jsx
- Unit
- admin.py
- test_passkeys.py
- package.json
- api
- test_email_codes.py
- gamification.py
- get_settings
- build.js
- User
- t
- services/contests.py
- with
- middleware.py
- run_once
- post
- services/social.py
- Profile.jsx
- dsl.py
- test_gmail_sender.py
- build3.js
- react
- Mascot
- Exercise
- test_practice.py
- _send_email_code
- Exercise.jsx
- review.py
- gmail_sender.py
- Icon
- lib.js
- Stats.jsx
- enroll
- api.js
- fill
- Listen.jsx
- test_runner.py
- Exercise
- QuizRunner.jsx
- ui.jsx
- guards.jsx
- services
- app.py
- section
- _MemoryStore
- run-examples.mjs
- shared.mjs
- unit
- get_hint
- make_charts3.py
- p
- uptime.yml
- GitError
- front.js
- mcq
- Settings
- validate_curriculum.py
- api
- runner
- seed.py
- login
- db
- order
- security/passkeys.py
- services
- hints.py
- test_mailer_upgrades_to_tls_before_sending
- Legal.jsx
- make_data.py
- start_unit
- RefreshToken
- delete_account
- export
- _RedisStore
- edge
- send
- shot_db.py
- caddy
- _make_engine
- web
- ch4.js
- curriculum/__init__.py
- disconnect
- environment
- redis
- compilerOptions
- next.config.mjs
- sw.js

## God Nodes (most connected - your core abstractions)
1. `User` - 147 edges
2. `get_settings()` - 114 edges
3. `enroll()` - 81 edges
4. `Exercise` - 74 edges
5. `t()` - 68 edges
6. `api()` - 62 edges
7. `run()` - 59 edges
8. `lesson()` - 48 edges
9. `Icon()` - 48 edges
10. `mcq()` - 48 edges

## Surprising Connections (you probably didn't know these)
- `_execute()` --indirect_call--> `err()`  [INFERRED]
  runner/app.py → backend/scripts/validate_curriculum.py
- `test_start_up_sync_runs_on_a_fresh_database()` --uses--> `Base`  [INFERRED]
  backend/tests/test_learning.py → backend/app/db.py
- `test_start_up_sync_runs_again_when_the_curriculum_changes()` --uses--> `AppMeta`  [INFERRED]
  backend/tests/test_learning.py → backend/app/models.py
- `run()` --references--> `post()`  [EXTRACTED]
  runner/app.py → backend/tests/test_gmail_sender.py
- `set_active()` --uses--> `User`  [INFERRED]
  backend/app/routers/admin.py → backend/app/models.py

## Import Cycles
- None detected.

## Communities (106 total, 28 thin omitted)

### Community 1 - "auth.py"
Cohesion: 0.10
Nodes (10): ensure_columns(), get_db(), PracticeAttempt, utcnow(), auth_limit(), me_out(), MeOut, get_current_user() (+2 more)

### Community 2 - "Codi.jsx"
Cohesion: 0.07
Nodes (41): metadata, Page(), BODY_MOTION, Codi(), EYES, FACE, hashString(), MOUTH (+33 more)

### Community 3 - "Unit"
Cohesion: 0.08
Nodes (31): Certificate, Course, TestAttempt, Unit, UserTest, _attempt(), _course(), start() (+23 more)

### Community 4 - "admin.py"
Cohesion: 0.11
Nodes (24): ActiveIn, _apply_exercises(), audit_log(), CourseIn, create_course(), create_lesson(), create_unit(), DebugIn (+16 more)

### Community 5 - "test_passkeys.py"
Cohesion: 0.20
Nodes (9): _add_passkey(), _sign_out(), SoftKey, test_add_passkey_then_sign_in_without_a_code(), test_bad_assertions_are_rejected(), test_challenges_are_single_use_and_bound_to_the_flow(), test_registration_checks(), test_remove_passkey() (+1 more)

### Community 6 - "package.json"
Cohesion: 0.06
Nodes (43): signInFromCodePage(), emailedCode(), signIn(), uniqueEmail(), dependencies, lenis@^1.3.27, motion@^13.4.6, next@^16.3.7 (+35 more)

### Community 7 - "api"
Cohesion: 0.11
Nodes (42): metadata, Page(), metadata, Page(), metadata, Page(), metadata, Page() (+34 more)

### Community 8 - "test_email_codes.py"
Cohesion: 0.22
Nodes (19): _code_email_html(), _age_last_send(), _code(), _enroll_by_email(), _login(), outbox(), test_a_code_dies_after_too_many_wrong_guesses(), test_asking_for_a_new_code_replaces_the_old_one() (+11 more)

### Community 9 - "gamification.py"
Cohesion: 0.09
Nodes (35): DailyChallengeClaim, LessonAttempt, UserBadge, XpEvent, answer(), complete(), answer(), AnswerIn (+27 more)

### Community 10 - "get_settings"
Cohesion: 0.06
Nodes (36): get_settings(), lifespan(), new_id(), auth_config(), csrf(), google_callback(), google_login(), me() (+28 more)

### Community 11 - "build.js"
Cohesion: 0.07
Nodes (30): A4, body1, body2, certs, doc, fs, lists, margin (+22 more)

### Community 12 - "User"
Cohesion: 0.07
Nodes (46): Base, AuditLog, Follow, Lesson, User, UserLesson, _email_code_hash(), encrypt() (+38 more)

### Community 13 - "t"
Cohesion: 0.10
Nodes (11): pr(), pr(), lesson(), t(), call(), js(), log(), js() (+3 more)

### Community 14 - "services/contests.py"
Cohesion: 0.12
Nodes (28): Contest, ContestEntry, answer(), _contest(), enter(), _entry(), finish(), leaderboard() (+20 more)

### Community 15 - "with"
Cohesion: 0.08
Nodes (35): defaults, runs-on, steps, runs-on, steps, run, runs-on, steps (+27 more)

### Community 16 - "middleware.py"
Cohesion: 0.08
Nodes (10): create_app(), BodySizeLimitMiddleware, limited_receive(), _BodyTooLarge, CSRFMiddleware, GlobalRateLimitMiddleware, _same_origin(), SecurityHeadersMiddleware (+2 more)

### Community 17 - "run_once"
Cohesion: 0.17
Nodes (8): _claim(), due(), run_once(), _streak(), test_failed_send_is_retried_later(), broken(), test_no_reminder_when_not_needed(), test_streak_reminder_is_sent_once_on_the_evening_it_would_end()

### Community 18 - "post"
Cohesion: 0.17
Nodes (24): set_role(), CodeIn, dev_login(), DevLoginIn, logout(), logout_all(), mfa_email_enable(), mfa_email_send() (+16 more)

### Community 19 - "services/social.py"
Cohesion: 0.08
Nodes (17): follow(), FollowIn, friends(), lookup(), _target(), unfollow(), leaderboard(), ProfileIn (+9 more)

### Community 20 - "Profile.jsx"
Cohesion: 0.15
Nodes (24): metadata, Page(), IconTile(), Modal(), audio(), setSoundEnabled(), soundEnabled(), vibrate() (+16 more)

### Community 21 - "dsl.py"
Cohesion: 0.12
Nodes (5): project(), run(), _fmt(), q(), rows_of()

### Community 22 - "test_gmail_sender.py"
Cohesion: 0.14
Nodes (19): _begin(), _connect_directly(), _fake_google(), _fake_http(), gmail_env(), _owner(), _Resp, _stored() (+11 more)

### Community 23 - "build3.js"
Cohesion: 0.11
Nodes (30): body(), bodyParts, certs, ch1(), ch2(), ch3(), ch4(), chapter() (+22 more)

### Community 24 - "react"
Cohesion: 0.20
Nodes (15): Page(), PublicOnly(), Parallax(), PREMIUM_EASE, Reveal(), ScrollProgress(), Word(), Words() (+7 more)

### Community 25 - "Mascot"
Cohesion: 0.15
Nodes (29): metadata, Page(), Confetti(), QuizMessage(), QuizSkeleton(), AnimatedNumber(), Icon(), Mascot() (+21 more)

### Community 26 - "Exercise"
Cohesion: 0.13
Nodes (21): _backdate(), _first_lesson(), _first_mcq(), test_admin_debug_mode(), test_ai_hint_falls_back_to_author_hint(), test_cannot_use_other_users_attempt(), test_complete_lesson_awards_xp_streak_badges(), test_course_counts_follow_learner_progress() (+13 more)

### Community 27 - "test_practice.py"
Cohesion: 0.28
Nodes (14): _wrong(), _answer_for(), _first_lesson_with_mistake(), _items(), _practise(), test_lesson_answers_build_the_review_schedule(), test_nothing_to_practise_before_any_lesson(), test_overview_lists_every_course() (+6 more)

### Community 28 - "_send_email_code"
Cohesion: 0.19
Nodes (7): _send_email_code(), email_code_resend_in(), EmailCodeThrottled, issue_email_code(), _live_email_code(), mask_email(), aware()

### Community 29 - "Exercise.jsx"
Cohesion: 0.20
Nodes (16): Console(), Editor(), FILE, HtmlPreview(), LANG_LABEL, prepareRunAnswer(), RunExercise(), BROWSER_LANGS (+8 more)

### Community 30 - "review.py"
Cohesion: 0.12
Nodes (14): ReviewItem, _attempt(), _course_id(), overview(), start(), StartIn, summary(), _aware() (+6 more)

### Community 31 - "gmail_sender.py"
Cohesion: 0.09
Nodes (16): GmailSender, decrypt(), _access_token(), connected(), disconnect(), exchange_code(), GmailError, _google_reason() (+8 more)

### Community 32 - "Icon"
Cohesion: 0.16
Nodes (20): metadata, Page(), metadata, Page(), courseTint(), ProgressBar(), cached(), groupSections() (+12 more)

### Community 33 - "lib.js"
Cohesion: 0.11
Nodes (23): asRuns(), border, borders, bullet(), captionFigure(), cell(), chapter(), D (+15 more)

### Community 34 - "Stats.jsx"
Cohesion: 0.13
Nodes (19): metadata, Page(), metadata, nunito, RootLayout(), viewport, Providers(), PwaProvider() (+11 more)

### Community 35 - "enroll"
Cohesion: 0.11
Nodes (14): enroll(), test_admin_test_email_is_admin_only(), test_unknown_targets(), _request(), test_admin_can_manage_content_and_it_is_audited(), test_client_ip_cannot_be_forged_with_proxy_secret(), test_client_ip_without_secret_keeps_old_behaviour(), test_forged_and_wrong_type_tokens_rejected() (+6 more)

### Community 36 - "api.js"
Cohesion: 0.16
Nodes (19): ApiError, clearCache(), csrfToken(), ensureCsrf(), memo, NO_REFRESH, refreshSession(), AuthContext (+11 more)

### Community 37 - "fill"
Cohesion: 0.17
Nodes (4): prog(), code(), course(), fill()

### Community 38 - "Listen.jsx"
Cohesion: 0.20
Nodes (20): ListenBar(), SpeakButton(), autoReadOn(), pickVoice(), RATES, read(), setAutoRead(), speechSupported() (+12 more)

### Community 39 - "test_runner.py"
Cohesion: 0.09
Nodes (21): by_slug(), course_of_lesson(), CourseInfo, CourseOverview, exercise(), _fresh_overview(), LessonInfo, _load_overview() (+13 more)

### Community 40 - "Exercise"
Cohesion: 0.06
Nodes (39): Exercise, _check_run(), public_exercise(), configured(), _run_own_runner(), run_tests(), RunnerUnavailable, warm() (+31 more)

### Community 41 - "QuizRunner.jsx"
Cohesion: 0.17
Nodes (23): metadata, Page(), Code(), Exercise(), Fill(), initialValue(), isAnswered(), Mcq() (+15 more)

### Community 42 - "ui.jsx"
Cohesion: 0.08
Nodes (30): metadata, Page(), metadata, Page(), AppShell(), DESKTOP_PILL, InstallButton(), MOBILE_PILL (+22 more)

### Community 43 - "guards.jsx"
Cohesion: 0.16
Nodes (14): metadata, Page(), AppLayout(), metadata, Page(), metadata, Page(), metadata (+6 more)

### Community 44 - "services"
Cohesion: 0.10
Nodes (19): fromService, generateValue, key, sync, value, name, property, type (+11 more)

### Community 45 - "app.py"
Cohesion: 0.14
Nodes (9): _check_key(), _execute(), health(), _limits(), _probe_network_isolation(), run(), _run(), RunIn (+1 more)

### Community 46 - "section"
Cohesion: 0.19
Nodes (6): section(), prog(), scan(), prog(), scan(), _lb()

### Community 48 - "run-examples.mjs"
Cohesion: 0.09
Nodes (20): formatSqlResult(), htmlOutput(), cache, collectLibs(), compileTs(), options(), ROOT_LIB, RUNNER_DTS (+12 more)

### Community 49 - "shared.mjs"
Cohesion: 0.19
Nodes (12): runHtml(), ready, BLOCKED_GLOBALS, cap(), errText(), formatJs(), lockDown(), OUTPUT_CAP (+4 more)

### Community 50 - "unit"
Cohesion: 0.26
Nodes (6): unit(), page(), starter_with(), styled(), page(), styled()

### Community 51 - "get_hint"
Cohesion: 0.13
Nodes (9): get_hint(), HintIn, _in_open_test(), status(), check(), client_ip(), dependency(), configured() (+1 more)

### Community 52 - "make_charts3.py"
Cohesion: 0.21
Nodes (6): count(), donut(), hbar(), count(), donut(), hbar()

### Community 53 - "p"
Cohesion: 0.36
Nodes (16): ch1(), ch2(), ch3(), ch4(), dataTables(), ch5Testing(), annexes(), ch6() (+8 more)

### Community 54 - "uptime.yml"
Cohesion: 0.12
Nodes (15): URL, jobs, ping, name, on, schedule, workflow_dispatch, permissions (+7 more)

### Community 55 - "GitError"
Cohesion: 0.18
Nodes (8): fnv(), GitError, hashId(), lineDiff(), runGitProgram(), sortedKeys(), text(), tokenize()

### Community 56 - "front.js"
Cohesion: 0.28
Nodes (14): certificates(), college(), cover(), declarationPages(), dotted(), listings(), preface(), blank() (+6 more)

### Community 58 - "Settings"
Cohesion: 0.18
Nodes (4): Settings, test_production_requires_smtp(), test_production_accepts_gmail_as_the_only_email_setup(), test_admin_emails_accepts_json_or_plain_commas()

### Community 59 - "validate_curriculum.py"
Cohesion: 0.32
Nodes (9): as_model(), check_run_patterns(), check_static(), compare(), err(), main(), run_compiled(), run_node_batch() (+1 more)

### Community 60 - "api"
Cohesion: 0.14
Nodes (14): build, cap_drop, depends_on, env_file, networks, read_only, restart, security_opt (+6 more)

### Community 61 - "runner"
Cohesion: 0.14
Nodes (14): PISTON_COMPILE_TIMEOUT, PISTON_DISABLE_NETWORKING, PISTON_MAX_PROCESS_COUNT, PISTON_OUTPUT_MAX_SIZE, PISTON_RUN_TIMEOUT, environment, image, networks (+6 more)

### Community 62 - "seed.py"
Cohesion: 0.29
Nodes (6): AppMeta, curriculum_digest(), _fill(), _hash(), _sync(), sync_curriculum()

### Community 63 - "login"
Cohesion: 0.19
Nodes (10): Passkey, list_passkeys(), login(), login_options(), LoginIn, register(), register_options(), RegisterIn (+2 more)

### Community 64 - "db"
Cohesion: 0.15
Nodes (13): environment, healthcheck, image, networks, restart, volumes, POSTGRES_DB, POSTGRES_PASSWORD (+5 more)

### Community 66 - "security/passkeys.py"
Cohesion: 0.20
Nodes (9): WebAuthnChallenge, authenticate(), login_options(), register(), registration_options(), rp(), _store_challenge(), _take_challenge() (+1 more)

### Community 67 - "services"
Cohesion: 0.17
Nodes (11): internal, networks, edge, egress, internal, services, volumes, caddy_config (+3 more)

### Community 68 - "hints.py"
Cohesion: 0.21
Nodes (6): _constructs(), _first_sentence(), local_hint(), _pick(), test_every_question_has_its_own_hint_that_never_gives_the_answer_away(), plat()

### Community 70 - "Legal.jsx"
Cohesion: 0.33
Nodes (8): metadata, Page(), metadata, Page(), Contact(), Page(), Privacy(), Terms()

### Community 72 - "start_unit"
Cohesion: 0.22
Nodes (3): start_unit(), page(), styled()

### Community 73 - "RefreshToken"
Cohesion: 0.23
Nodes (12): RecoveryCode, RefreshToken, _clean(), new_recovery_codes(), remaining_recovery_codes(), use_recovery_code(), issue_refresh_token(), revoke_all_for_user() (+4 more)

### Community 74 - "delete_account"
Cohesion: 0.24
Nodes (3): delete_account(), DeleteIn, send_confirm_code()

### Community 77 - "edge"
Cohesion: 0.20
Nodes (10): cap_drop, depends_on, image, networks, read_only, restart, security_opt, tmpfs (+2 more)

### Community 78 - "send"
Cohesion: 0.10
Nodes (12): MailError, send(), _send_brevo(), test_learner_sign_in_error_does_not_leak_the_provider_reason(), refuse(), boom(), test_mailer_rejects_header_injection(), test_enabled_but_not_connected_says_what_to_do() (+4 more)

### Community 80 - "caddy"
Cohesion: 0.22
Nodes (9): depends_on, environment, image, networks, ports, restart, volumes, DOMAIN (+1 more)

### Community 81 - "_make_engine"
Cohesion: 0.25
Nodes (4): _drop_param(), _is_pooled(), _make_engine(), normalise_url()

### Community 82 - "web"
Cohesion: 0.25
Nodes (8): web, build, cap_drop, networks, read_only, restart, security_opt, tmpfs

### Community 83 - "ch4.js"
Cohesion: 0.25
Nodes (7): ch4Report(), D, fs, ORDER, schema, TITLE, TYPE()

### Community 86 - "environment"
Cohesion: 0.29
Nodes (7): environment, ALLOWED_HOSTS, DATABASE_URL, ENV, GOOGLE_REDIRECT_URI, PUBLIC_URL, REDIS_URL

### Community 87 - "redis"
Cohesion: 0.40
Nodes (5): command, image, networks, restart, redis

### Community 88 - "compilerOptions"
Cohesion: 0.50
Nodes (3): compilerOptions, baseUrl, paths

## Knowledge Gaps
- **1 isolated node(s):** `../typescript/typescript.mjs`
  These have ≤1 connection - possible missing edges. (Counts symbols only; 690 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `User` to `auth.py`, `Unit`, `admin.py`, `test_passkeys.py`, `test_email_codes.py`, `gamification.py`, `get_settings`, `services/contests.py`, `run_once`, `post`, `services/social.py`, `test_gmail_sender.py`, `Exercise`, `test_practice.py`, `_send_email_code`, `review.py`, `get_hint`, `security/passkeys.py`, `RefreshToken`, `disconnect`?**
  _High betweenness centrality (0.061) - this node is a cross-community bridge._
- **Are the 106 inferred relationships involving `User` (e.g. with `set_active()` and `set_role()`) actually correct?**
  _`User` has 106 INFERRED edges - model-reasoned connections that need verification._
- **What connects `../typescript/typescript.mjs` to the rest of the system?**
  _1 weakly-connected nodes found - possible missing edges._
- **Should `auth.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10033320992225102 - nodes in this community are weakly interconnected._
- **Why does `get_settings()` connect `get_settings` to `auth.py`, `admin.py`, `test_email_codes.py`, `gamification.py`, `User`, `middleware.py`, `run_once`, `post`, `test_gmail_sender.py`, `_send_email_code`, `gmail_sender.py`, `enroll`, `Exercise`, `get_hint`, `Settings`, `seed.py`, `security/passkeys.py`, `test_mailer_upgrades_to_tls_before_sending`, `RefreshToken`, `send`?**
  _High betweenness centrality (0.046) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `get_settings()` (e.g. with `.is_production()` and `.validate_for_production()`) actually correct?**
  _`get_settings()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `Codi.jsx` be split into smaller, more focused modules?**
  _Cohesion score 0.06588235294117648 - nodes in this community are weakly interconnected._