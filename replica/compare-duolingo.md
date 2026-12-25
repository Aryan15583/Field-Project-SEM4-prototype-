# Codeingo vs Duolingo: feature comparison and what to improve

Written 2026-12-25 from Codeingo's code (main at d8d2dd5, plus feature/feedback-star-bookmark) and Duolingo's
long-standing public features. Duolingo is only the comparison point. Copy the **mechanics** (they're generic game
design), never the name, mascot, colours or wording. See `brand.md`.

## Side by side

| Area | Duolingo | Codeingo today | Verdict |
| --- | --- | --- | --- |
| Lesson path | Winding unit path, sections | Winding path, units, Beginner→Expert sections, 10 courses | ✅ on par |
| Exercise types | Pick, match, type, speak, listen | MCQ, fill, word bank, order, **write and run real code** | ✅ ahead (real code) |
| XP | Per lesson, bonuses | Per lesson, perfect bonus | ✅ |
| Daily goal | 10/20/30/50 XP | Casual/Regular/Serious/Intense, same numbers | ✅ |
| Streak | Day streak + **streak freeze**, streak repair | Day streak, best streak; a missed day **resets to 1** | ❌ gap: no forgiveness |
| Hearts | Lose on mistakes, refill over time, practise to earn back | Lose on mistakes, timed refill, practice | ✅ |
| Daily quests | 3 small rotating goals a day, chest reward | One daily challenge question | ⚠️ partial |
| Leagues | 10 tiers, top 7 promoted, bottom demoted weekly | Weekly XP ranking (friends/global), **no tiers** | ⚠️ partial: no stakes |
| Badges | Many achievements with levels | 12 badges, no levels | ⚠️ partial |
| Mistakes review | Personalised practice | Spaced-repetition practice from mistakes | ✅ |
| Test out / placement | Jump ahead with a test | Chapter tests with "tested out" | ✅ |
| Friends | Follow, friend quests | Follow, friend codes, friends board | ⚠️ no shared goals |
| Contests / events | Limited-time events | Weekly contests with live leaderboard | ✅ ahead |
| Reminders | Push notifications, widget | Streak reminder **emails** only | ⚠️ partial |
| Recap | Yearly "year in review" | none | ❌ gap |
| Boosts | Double-XP boosts, combo bonus | none | ❌ gap |
| Tutor | Explain my answer (paid) | Free AI hints from Codi | ✅ ahead |
| Certificates | Score reports | Shareable course certificates | ✅ ahead |
| Accessibility | | Read-aloud, keyboard, reduced motion, AA contrast | ✅ |

**Where Codeingo already wins:** you write and run real code (graded on the server), the AI tutor is free, and
there are weekly contests and certificates. Those belong on the landing page.

## Ranked improvements (most impact per effort first)

1. **Streak freeze.** Losing a 40-day streak to one sick day is the top reason learners quit gamified apps.
   Give everyone one freeze, earn more (max 2) at streak milestones. A missed day uses a freeze instead of
   resetting. Small: two columns on `users`, logic in `award_xp`, a snowflake on the streak counter. ~1 day.
2. **Daily quests.** Three small goals a day picked from a pool ("Earn 30 XP", "Finish 2 lessons", "Get 5 in a
   row right", "Run your code 3 times", "Do a practice round"). Finishing all three gives bonus XP or a freeze.
   Gives every visit a reason, even with no time for a full lesson. Medium: one table, a quest card on Learn. ~2 days.
3. **League tiers with promotion.** Bronze → Silver → Gold → … Each week the top 5 of a group move up and the
   bottom 5 move down. Turns the leaderboard from a list into a goal. Medium: tier on users, weekly job (the
   reminders job runner can host it). ~2–3 days.
4. **Combo bonus.** +1 XP per answer after 5 correct in a row, shown as a streak flame in the lesson. Small.
5. **Weekly recap email/screen.** "This week: 140 XP, 6 lessons, best language Python, top 10% of your league."
   Re-uses the email sender. Small–medium.
6. **Badge levels.** Turn the 12 badges into tiers (Streak I/II/III at 3/7/30 days etc.). Small.
7. **Friend quests.** A weekly shared XP goal with one friend. Medium; do it after daily quests exist.
8. **Web push reminders** (opt-in, PWA). Medium; email already covers the basics.

Not recommended: a gem shop or paid tier. It adds a currency, an economy to balance and payments, for little
learning value at this stage.

## Suggested first batch

**1 + 2 (streak freeze and daily quests):** the two biggest reasons to come back tomorrow, both small, both
fully server-side (no trust in the client), and they fit the existing gamification service.
