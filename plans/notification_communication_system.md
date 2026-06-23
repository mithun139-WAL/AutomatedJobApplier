# Notification & Communication System Architecture

**Version:** 1.0
**Date:** 2026-06-11
**System:** AI-Powered Job Search Operating System
**Classification:** Architecture — Pre-Implementation
**Stack:** Python 3.13+, FastAPI, PostgreSQL 16, Redis Streams, RabbitMQ (V2), NATS (V3), Apprise, Mailpit, Listmonk

---

## Table of Contents

1. [System Overview](#section-1-system-overview)
2. [Project Structure](#section-2-project-structure)
3. [Notification Pipeline](#section-3-notification-pipeline)
4. [Event Architecture](#section-4-event-architecture)
5. [Channel Architecture](#section-5-channel-architecture)
6. [Notification Preference Engine](#section-6-notification-preference-engine)
7. [Rule Engine](#section-7-rule-engine)
8. [Template Engine](#section-8-template-engine)
9. [Email Delivery Architecture](#section-9-email-delivery-architecture)
10. [Telegram Integration](#section-10-telegram-integration)
11. [Discord and Slack Integration](#section-11-discord-and-slack-integration)
12. [In-App Notification Engine](#section-12-in-app-notification-engine)
13. [Delivery Tracking Engine](#section-13-delivery-tracking-engine)
14. [Retry and Failure Management](#section-14-retry-and-failure-management)
15. [Digest Engine](#section-15-digest-engine)
16. [Observability](#section-16-observability)
17. [Event Driven Integration](#section-17-event-driven-integration)
18. [Testing Strategy](#section-18-testing-strategy)
19. [Scalability Review](#section-19-scalability-review)
20. [Open Source Tooling](#section-20-open-source-tooling)
21. [Final Recommendations](#section-21-final-recommendations)

---

## Section 1: System Overview

### Purpose

The Notification & Communication System is the nervous system of the Job Search Operating System. It receives domain events from every engine — application submitted, interview scheduled, ATS evaluation completed, skill recommendation generated — and delivers timely, personalized notifications to users across multiple channels.

Its job is not just to send messages. It must decide what to send, when to send, where to send, how often to send, and whether the message was received. It respects user preferences, quiet hours, rate limits, and channel capabilities. It handles failure, retry, delivery tracking, and digest aggregation.

### Responsibilities

| Responsibility | Description |
|---|---|
| Event ingestion | Subscribe to domain events from the event bus (Redis Streams / Kafka / RabbitMQ) |
| Event filtering | Filter events based on user preferences, notification rules, and quiet hours |
| Rule evaluation | Apply notification rules to determine if, when, and how to notify for each event |
| Template selection | Select and render the appropriate message template for each channel |
| Channel routing | Route notifications to the user's preferred channels in priority order |
| Delivery execution | Send notifications via channel adapters (Email, Telegram, Discord, Slack, In-App) |
| Delivery tracking | Track delivery status: sent, delivered, opened, clicked, failed |
| Retry management | Retry failed deliveries with exponential backoff and circuit breaker |
| Digest aggregation | Aggregate multiple events into periodic digests (daily, weekly) |
| Preference management | Store and enforce user notification preferences per channel, category, and priority |
| Quiet hours enforcement | Suppress non-critical notifications during user-defined quiet hours |
| Rate limiting | Enforce per-channel rate limits to avoid provider throttling |
| In-app feed | Maintain an in-app notification feed with read/unread tracking |

### Boundaries

| Inside Scope | Outside Scope |
|---|---|
| Notification event processing | Domain event generation (owned by domain engines) |
| Template rendering | Template content authoring (done via admin UI or seed data) |
| Channel delivery | Frontend UI for in-app notification display |
| Delivery tracking and analytics | User authentication and session management |
| Preference storage and enforcement | User preference UI (done via frontend) |
| Retry and failure management | Original domain event processing |
| Digest generation | Event source data modification |
| Rate limiting per channel | Global system rate limiting (done via API gateway) |
| Quiet hours enforcement | Timezone detection (user-provided) |

### Inputs

| Input | Source | Format |
|---|---|---|
| Domain events | Event bus (Redis Streams) | Structured JSON with event_type, aggregate_id, payload, metadata |
| User preferences | Notification preferences service | Channel prefs, frequency, quiet hours, categories |
| User contact info | Identity service | Email, Telegram chat ID, Discord webhook, Slack webhook |
| Notification templates | Template repository | Jinja2/HTML templates with variables |
| Delivery receipts | Channel providers | Status: delivered, opened, clicked, failed, bounced |
| Rate limit config | Configuration | Max per minute/hour per channel per user |

### Outputs

| Output | Description | Channel |
|---|---|---|
| Transactional notifications | Real-time event-triggered messages | Email, Telegram, Discord, Slack, In-App |
| Digest notifications | Aggregated periodic summaries | Email, In-App |
| Delivery receipts | Status updates for sent notifications | Tracking system, analytics |
| Notification feed | In-app notification history with read/unread | In-App (API + WebSocket) |
| Analytics events | Delivery metrics for observability | Analytics pipeline |

### Success Metrics

| Metric | Target | Measurement |
|---|---|---|
| Delivery latency (real-time) | <10s P95 from event to notification sent | Event timestamp vs delivery timestamp |
| Delivery success rate | >99% | Successful deliveries / total attempts (after retries) |
| In-app delivery latency | <1s P95 | Event to in-app feed visible |
| Email delivery rate | >97% | Emails accepted by provider / total email attempts |
| Open rate | >40% | Unique opens / delivered emails |
| Click-through rate | >15% | Unique clicks / delivered notifications |
| Digest generation time | <60s P95 | Trigger to digest sent |
| Failure recovery rate | >95% | Notifications delivered after at least 1 retry |
| Preference enforcement accuracy | 100% | No notifications sent during quiet hours or for disabled categories |

### Architecture Diagram

```
+------------------------------------------------------------------+
|                      Event Sources                                 |
|                                                                   |
|  Job      Resume   ATS      App      Interview  Offer   Skill    |
|  Matched  Optim.  Completed Submitted Scheduled Received Recd.   |
+----+-------+------+---------+----------+---------+-------+------+
     |       |      |         |          |         |       |
     v       v      v         v          v         v       v
+------------------------------------------------------------------+
|                    Event Bus (Redis Streams V1)                    |
|                    RabbitMQ / Kafka (V2+)                         |
+----------------------------+-------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                   Notification Pipeline                            |
|                                                                   |
|  +------------+  +-----------+  +----------+  +---------------+   |
|  | Event      |  | Rule      |  | Template |  | Channel       |   |
|  | Processor  |  | Evaluator |  | Renderer |  | Router        |   |
|  +------------+  +-----------+  +----------+  +-------+-------+   |
|                                                        |          |
|  +------------+  +-----------+  +----------+           |          |
|  | Delivery   |  | Retry     |  | Digest   |           |          |
|  | Executor   |  | Manager   |  | Engine   |           |          |
|  +------------+  +-----------+  +----------+           |          |
|                                                        |          |
|  +--------------------------------------------------+  |          |
|  | Delivery Queue (per channel, per user priority)  |--+          |
|  +--------------------------------------------------+             |
+----------------------------+-------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                    Channel Adapters                                |
|                                                                   |
|  +--------+  +----------+  +---------+  +-------+  +-----------+  |
|  | Email   |  | Telegram |  | Discord |  | Slack |  | In-App    |  |
|  | (SMTP/  |  | (Bot     |  | (Webhook|  | (Web- |  | (WebSocket|  |
|  |  API)   |  |  API)    |  |  based) |  | hook) |  |  + REST)  |  |
|  +--------+  +----------+  +---------+  +-------+  +-----------+  |
+----------------------------+-------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                    Delivery Tracking Layer                         |
|                                                                   |
|  +----------------+  +----------------+  +---------------------+  |
|  | Track Send     |  | Track Open     |  | Track Click        |  |
|  | (status: sent) |  | (pixel/read)   |  | (redirect tracking)|  |
|  +----------------+  +----------------+  +---------------------+  |
+----------------------------+-------------------------------------+
                             |
                             v
+------------------------------------------------------------------+
|                    Storage Layer                                   |
|                                                                   |
|  +----------------+  +----------------+  +---------------------+  |
|  | PostgreSQL     |  | Redis          |  | S3/MinIO           |  |
|  | (notifications,|  | (delivery      |  | (email attachments,|  |
|  |  templates,    |  |  queue,        |  |  rendered          |  |
|  |  preferences,  |  |  rate limiters,|  |  templates)        |  |
|  |  tracking)     |  |  locks)        |  |                     |  |
|  +----------------+  +----------------+  +---------------------+  |
+------------------------------------------------------------------+
```

---

## Section 2: Project Structure

### Directory Layout

```
backend/app/
+-- notifications/
|   +-- __init__.py
|   +-- core/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractChannel, Notification, DeliveryStatus
|   |   +-- config.py                # Notification config (retries, rate limits, timeouts)
|   |   +-- errors.py                # NotificationError hierarchy
|   |   +-- types.py                 # ChannelType, EventType, Priority, DeliveryState
|   +-- consumers/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractEventConsumer (subscribe to event bus)
|   |   +-- event_consumer.py        # Generic event consumer for Redis Streams
|   |   +-- event_mapper.py          # Maps domain events to notification events
|   +-- pipeline/
|   |   +-- __init__.py
|   |   +-- orchestrator.py          # Main pipeline orchestrator
|   |   +-- filter.py                # Event filter (preferences, quiet hours)
|   |   +-- deduplicator.py          # Deduplication within time window
|   |   +-- priority.py              # Priority assignment and ordering
|   +-- rules/
|   |   +-- __init__.py
|   |   +-- engine.py                # Rule evaluation engine
|   |   +-- registry.py              # Rule registry - maps event_type to rules
|   |   +-- conditions.py            # Rule conditions (always, threshold, digest-only, etc.)
|   |   +-- actions.py               # Rule actions (send_now, queue_for_digest, suppress)
|   +-- templates/
|   |   +-- __init__.py
|   |   +-- manager.py               # Template CRUD and version management
|   |   +-- renderer.py              # Template rendering (Jinja2)
|   |   +-- selector.py              # Template selection by event_type + channel
|   |   +-- localization.py          # Locale-aware template selection (future)
|   |   +-- library/                 # Built-in template defaults
|   |       +-- email/
|   |       |   +-- application_submitted.html
|   |       |   +-- interview_scheduled.html
|   |       |   +-- offer_received.html
|   |       |   +-- rejection_received.html
|   |       |   +-- digest_daily.html
|   |       |   +-- digest_weekly.html
|   |       +-- telegram/
|   |       |   +-- application_submitted.txt
|   |       |   +-- interview_scheduled.txt
|   |       |   +-- offer_received.txt
|   |       +-- discord/
|   |       |   +-- application_update.md
|   |       |   +-- status_alert.md
|   |       +-- slack/
|   |       |   +-- application_update.json
|   |       |   +-- status_alert.json
|   |       +-- in_app/
|   |           +-- notification.html
|   +-- channels/
|   |   +-- __init__.py
|   |   +-- base.py                  # AbstractChannel (send, validate, health)
|   |   +-- email.py                 # EmailChannel (SMTP + transactional API)
|   |   +-- telegram.py              # TelegramChannel (Bot API)
|   |   +-- discord.py               # DiscordChannel (Webhook)
|   |   +-- slack.py                 # SlackChannel (Webhook + Block Kit)
|   |   +-- in_app.py                # InAppChannel (PostgreSQL + WebSocket)
|   |   +-- registry.py              # Channel registry by type
|   |   +-- factory.py               # Channel factory (creates from config)
|   +-- preferences/
|   |   +-- __init__.py
|   |   +-- manager.py               # Preference CRUD and validation
|   |   +-- resolver.py              # Resolves effective preferences (user default -> global -> channel)
|   |   +-- quiet_hours.py           # Quiet hours evaluation
|   |   +-- rate_limiter.py          # Per-channel per-user rate limiter
|   +-- delivery/
|   |   +-- __init__.py
|   |   +-- queue.py                 # Delivery queue (Redis sorted set by priority)
|   |   +-- executor.py              # Delivery executor (dequeue -> send -> track)
|   |   +-- tracker.py               # Delivery status tracker (sent, delivered, opened, clicked, failed)
|   |   +-- retry.py                 # Retry manager (exponential backoff, circuit breaker)
|   |   +-- deduplicator.py          # Delivery deduplication (idempotency keys)
|   +-- digests/
|   |   +-- __init__.py
|   |   +-- engine.py                # Digest engine (aggregate events -> render -> send)
|   |   +-- collector.py             # Digest event collector (time-windowed)
|   |   +-- categorizer.py           # Digest event categorizer (by event type)
|   |   +-- scheduler.py             # Digest scheduler and trigger management
|   +-- tracking/
|   |   +-- __init__.py
|   |   +-- open_tracker.py          # Open tracking (pixel-based for email)
|   |   +-- click_tracker.py         # Click tracking (redirect through tracking URL)
|   |   +-- webhook_receiver.py      # Channel provider webhooks (bounce, complaint)
|   |   +-- analytics.py             # Delivery analytics and metrics export
|   +-- observability/
|       +-- __init__.py
|       +-- metrics.py               # Prometheus metrics for notifications
|       +-- logger.py                # Structured logging for notification events
```

### Responsibility Breakdown

| Package | Responsibility |
|---|---|
| `core/` | Base types and abstractions for the entire notification system |
| `consumers/` | Event bus subscription, domain event consumption, event mapping |
| `pipeline/` | Main orchestration: filter, deduplicate, prioritize, route |
| `rules/` | Rule evaluation: when and how to notify for each event type |
| `templates/` | Template storage, versioning, rendering, localization |
| `channels/` | Channel adapters: send, validate, health check |
| `preferences/` | User preference management, resolution, quiet hours, rate limiting |
| `delivery/` | Delivery queue, execution, tracking, retry, deduplication |
| `digests/` | Digest aggregation, categorization, scheduling |
| `tracking/` | Open tracking, click tracking, provider webhooks, analytics |
| `observability/` | Metrics, structured logging for all notification operations |

---

## Section 3: Notification Pipeline

### Workflow

```
+------------------------------------------------------------------+
|                     Notification Pipeline                          |
|                                                                   |
|  +------------------+                                              |
|  | 1. Event Arrival |                                              |
|  +--------+---------+                                              |
|           |                                                        |
|           | Domain event received from event bus                   |
|           | Contains: event_type, aggregate_id, user_id, payload   |
|           v                                                        |
|  +------------------+                                              |
|  | 2. Event Mapping |                                              |
|  +--------+---------+                                              |
|           |                                                        |
|           | Map domain event to notification event type            |
|           | Extract: user_id, priority, category, channel hints    |
|           v                                                        |
|  +------------------+                                              |
|  | 3. Preference    |                                              |
|  |    Check         |  Check user notification preferences         |
|  +--------+---------+  - Is this category enabled?                 |
|           |             - Is this channel allowed?                 |
|           |             - Are we in quiet hours?                   |
|           |             - Has user hit rate limit?                 |
|           v                                                        |
|  +------------------+                                              |
|  | 4. Deduplication  |                                              |
|  +--------+---------+  Check if identical notification sent        |
|           |             within dedup window (configurable)         |
|           v                                                        |
|  +------------------+                                              |
|  | 5. Rule          |                                              |
|  |    Evaluation    |  Apply notification rules:                   |
|  +--------+---------+  - Critical: send immediately all channels   |
|           |             - Important: send immediately pref channel |
|           |             - Informational: queue for digest          |
|           |             - Digest-only: aggregate                   |
|           v                                                        |
|  +------------------+                                              |
|  | 6. Channel       |                                              |
|  |    Routing       |  Select channel(s) based on:                 |
|  +--------+---------+  - User preferences                          |
|           |             - Rule requirements                        |
|           |             - Channel availability                     |
|           |             - Channel priority ordering                |
|           v                                                        |
|  +------------------+                                              |
|  | 7. Template      |                                              |
|  |    Selection     |  Select template by:                         |
|  +--------+---------+  - event_type + channel + locale             |
|           |             Render with event payload variables        |
|           v                                                        |
|  +------------------+                                              |
|  | 8. Enqueue       |                                              |
|  +--------+---------+  Push to delivery queue                      |
|           |             - Priority-sorted (critical first)         |
|           |             - Per-channel queue                        |
|           |             - With idempotency key                     |
|           v                                                        |
|  +------------------+                                              |
|  | 9. Delivery      |                                              |
|  +--------+---------+  Dequeue and send via channel adapter        |
|           |             - Email: SMTP / transactional API          |
|           |             - Telegram: Bot API                        |
|           |             - Discord: Webhook                         |
|           |             - Slack: Webhook                           |
|           |             - In-App: WebSocket push + DB write        |
|           v                                                        |
|  +------------------+                                              |
|  | 10. Tracking     |                                              |
|  +--------+---------+  Record delivery event:                      |
|           |             - sent_at, provider_response               |
|           |             - Add open/click tracking (email)          |
|           |             - Set status: delivered / failed           |
|           v                                                        |
|  +------------------+                                              |
|  | 11. Retry or     |                                              |
|  |     Complete     |  If failed and retries remain:               |
|  +------------------+  - Enqueue with backoff delay                |
|                        - Update retry_count                        |
|                        If exhausted: mark permanently_failed       |
|                        - Trigger alert if critical                 |
+------------------------------------------------------------------+
```

### Pipeline Execution Model

```
Real-time Pipeline (event-driven):
  Event -> Consumer -> Filter -> Rule -> Route -> Render -> Queue -> Deliver -> Track
  Latency target: <10s P95 for real-time notifications
  Triggered by: event bus subscription

Digest Pipeline (scheduled):
  Digest trigger -> Collect pending digest events -> Categorize
    -> Render digest template -> Queue digest -> Deliver -> Track
  Triggered by: cron schedule (daily, weekly)

Delivery Worker (background):
  Dequeue priority-sorted notifications -> Send via channel adapter
    -> Record delivery status -> Handle retry -> Update tracking
  Runs as: background worker process (multiple workers per channel)
```

### Data Flow Rules

| Rule | Description |
|---|---|
| At-least-once delivery | Delivery queue preserves notifications until acknowledged. Acknowledgment only on successful send. |
| Idempotent delivery | Each notification carries an idempotency key. Channel adapters check before sending duplicate. |
| Ordered delivery per user | Critical notifications are always delivered before informational for the same user. |
| No-starvation guarantee | Low-priority notifications age-gain priority; after 1 hour in queue, they match critical priority. |
| Graceful degradation | If a channel is down, route to next available channel. If all channels fail, queue for retry. |
| Delivery receipts required | Every send must produce a delivery receipt. Missing receipt after timeout triggers retry. |
| Sensitive content protection | Never include tokens, passwords, or PII in notification payloads. |

---

## Section 4: Event Architecture

### Event Mapping

Each domain event maps to a notification event that determines how the notification system should process it.

```
Domain Event                    | Notification Type       | Priority  | Category
-------------------------------|------------------------|-----------|------------------
JobMatched                     | job_match_found         | Informational | application
ResumeOptimized                | resume_optimized        | Informational | resume
ATSCompleted                  | ats_score_ready         | Informational | ats
ApplicationReady              | application_ready       | Important   | application
ApplicationSubmitted          | application_submitted   | Important   | application
ApplicationStatusChanged      | application_status      | Critical (rejection) | application
                               |                         | Important (other)    |
InterviewScheduled            | interview_scheduled     | Critical   | interview
InterviewCompleted             | interview_completed     | Important  | interview
OfferReceived                  | offer_received          | Critical   | application
RejectionReceived              | rejection_received      | Critical   | application
CareerInsightGenerated        | career_insight          | Informational | career
SkillRecommendationGenerated  | skill_recommendation    | Informational | learning
```

### Event Schema

Every notification event carries a standardized envelope:

```
NotificationEvent:
  id: UUID (unique, idempotency key)
  event_type: str (e.g., "application_submitted")
  domain_event_type: str (original domain event type)
  user_id: UUID
  aggregate_id: UUID (application_id, interview_id, etc.)
  priority: str (critical | important | informational | digest)
  category: str (application | interview | resume | ats | career | learning)
  channel_hints: list[str] | None (user-specified channel preference override)
  created_at: datetime (when the domain event occurred)
  payload:
    # Event-specific data (no PII beyond what user already has access to)
    title: str (short title for the notification)
    summary: str (one-line summary)
    details: dict (event-specific structured data)

  # Digest metadata
  digest_only: bool (if True, never send real-time, only in digest)
  digest_group: str | None (grouping key for digest categorization)

  # Routing
  routing:
    preferred_channels: list[str] | None
    force_channel: str | None (for critical events that must use specific channel)
    locale: str | None (RFC 5646 language tag)
```

### Event Handler Architecture

```
+------------------------------------------------------------------+
|                     Event Handler Registry                        |
|                                                                   |
|  For each event_type, a handler is registered that:               |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | Event: application_submitted                                |  |
|  | Handlers:                                                   |  |
|  |   1. NotificationEventBuilder -> creates NotificationEvent   |  |
|  |   2. PreferenceFilter -> checks user preferences             |  |
|  |   3. RuleEvaluator -> applies rules -> route/digest/suppress |  |
|  |   4. ChannelRouter -> selects channels                       |  |
|  |   5. TemplateRenderer -> renders for each channel            |  |
|  |   6. DeliveryEnqueuer -> pushes to delivery queue            |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Event-specific logic is minimal; most behavior is generic:       |
|                                                                   |
|  Critical events (offer, rejection, interview scheduled):         |
|  - Send immediately to ALL enabled channels                      |
|  - Bypass quiet hours (user configurable)                        |
|  - Retry aggressively (5 attempts, 30s backoff)                  |
|                                                                   |
|  Important events (submitted, status change, completed):          |
|  - Send immediately to preferred channel                         |
|  - Respect quiet hours                                           |
|  - Retry normally (3 attempts, 5min backoff)                     |
|                                                                   |
|  Informational events (matched, optimized, insight):              |
|  - Send to preferred channel (usually in-app only)               |
|  - If user has "digest only" for this category -> queue digest   |
|  - Retry minimally (1 attempt)                                   |
|                                                                   |
|  Digest events:                                                  |
|  - Never send real-time                                          |
|  - Store in digest_event_store                                   |
|  - Wait for digest trigger                                       |
|                                                                   |
|  Rejection events:                                               |
|  - Always send (even if user has disabled application category)  |
|  - Send to all enabled channels                                  |
|  - Include "next steps" in payload                               |
+------------------------------------------------------------------+
```

---

## Section 5: Channel Architecture

### Channel Abstraction

```
AbstractChannel:
  channel_type: str (email | telegram | discord | slack | in_app)

  async def send(self, notification: Notification) -> DeliveryReceipt:
      """
      Send a notification through this channel.
      Returns: DeliveryReceipt with status, provider_response, timestamp
      Raises: ChannelError on failure (network, auth, rate limit)
      """
      ...

  async def validate(self) -> bool:
      """
      Validate channel configuration is correct.
      Checks: credentials, webhook URLs, API connectivity
      """
      ...

  async def health(self) -> ChannelHealth:
      """
      Returns channel health status.
      - available: ready to send
      - degraded: working but rate limited
      - unavailable: configuration issue or provider down
      """
      ...

  @property
  def rate_limit_config(self) -> RateLimitConfig:
      """Returns per-channel rate limit configuration."""
      ...
```

### Channel Capability Matrix

| Capability | Email | Telegram | Discord | Slack | In-App |
|---|---|---|---|---|---|
| Rich text | HTML | Markdown | Markdown | Block Kit | HTML |
| Attachments | Yes | Yes (limited) | Yes | Yes (limited) | No |
| Open tracking | Pixel | Read receipts | No | No | Read status |
| Click tracking | URL redirect | URL redirect | URL redirect | URL redirect | Native click |
| Threading | No | No | Threads | Threads | No |
| Priority marking | Yes (X-Priority) | Pin message | Pin message | Pin message | Badge count |
| Batch sending | Yes (SMTP) | No | No | No | Yes |
| Rate limits | SMTP: configurable | 30 msg/sec per bot | 5 req/sec per webhook | 1 req/sec per webhook | N/A (internal) |
| Max content | 10MB | 4096 chars | 2000 chars | 4000 chars | 5000 chars |
| Delivery guarantee | Best effort (SMTP) | At-least-once | At-least-once | At-least-once | Exactly-once |

### Architecture

```
+------------------------------------------------------------------+
|                     Channel Registry                              |
|                                                                   |
|  ChannelFactory creates channel instances from config:            |
|                                                                   |
|  Config:                                                          |
|    notifications:                                                 |
|      email:                                                       |
|        provider: "smtp" | "mailpit" | "postal" | "listmonk"      |
|        smtp_host: "..."                                           |
|        smtp_port: 587                                             |
|        smtp_user: "..."                                           |
|        from_address: "noreply@..."                                |
|      telegram:                                                    |
|        bot_token_ref: "secrets/telegram-bot-token"                |
|      discord:                                                     |
|        default_webhook_url_ref: "..."                             |
|      slack:                                                       |
|        default_webhook_url_ref: "..."                             |
|      in_app:                                                      |
|        websocket_enabled: true                                    |
|                                                                   |
|  Each channel adapter:                                            |
|  1. Validates config on startup                                    |
|  2. Reports health status                                         |
|  3. Handles provider-specific:                                    |
|     - Authentication (tokens, webhooks, API keys)                 |
|     - Rate limiting (per-provider limits)                        |
|     - Error classification (transient vs permanent)               |
|     - Response parsing (extract delivery_id, status)              |
|  4. Normalizes responses to DeliveryReceipt                      |
+------------------------------------------------------------------+
```

### Channel Selection Strategy

```
For each notification event:

1. Start with user's preferred channels (ordered by priority)
2. Remove channels that are unavailable (health check failed)
3. Remove channels that user has disabled for this category
4. Remove channels that have exceeded rate limit for this user
5. Apply rule-based channel requirements:
   - Critical events: if email is in preferred list, always use email
   - Rejection: use all enabled channels
   - Digest: use only channels supporting digests (email, in-app)
6. Select top N channels (default: 1 for informational, all for critical)
7. Route to each selected channel in parallel
```

---

## Section 6: Notification Preference Engine

### Preference Model

```
UserNotificationPreferences:
  # Global defaults (applied to all categories)
  global:
    enabled: bool (default: true)
    quiet_hours:
      enabled: bool
      timezone: str (IANA timezone, e.g., "America/New_York")
      start_time: str (HH:MM, local time)
      end_time: str (HH:MM, local time)
      bypass_for_critical: bool (default: true)
    digest_frequency: str (none | daily | weekly)

  # Per-category overrides
  categories:
    application:
      enabled: bool
      channels:
        email: { enabled: true, priority: 1 }
        telegram: { enabled: true, priority: 2 }
        in_app: { enabled: true, priority: 3 }
      priority_threshold: str (critical | important | informational)
      # Only events at or above this priority trigger real-time notifications
      # Events below this threshold go to digest
    interview: { ... }
    resume: { ... }
    ats: { ... }
    career: { ... }
    learning: { ... }

  # Rate limits (per channel per category)
  rate_limits:
    email:
      max_per_hour: 10
      max_per_day: 50
    telegram:
      max_per_hour: 20
      max_per_day: 100
```

### Preference Resolution Algorithm

```
resolve_preferences(user_id, event_category, channel_type):

  1. Start with system defaults (global defaults from config)
  2. Merge with user's global preferences
  3. Merge with user's category-specific preferences for event_category
  4. If category-specific channel override exists for channel_type, apply it
  5. Check quiet hours:
     a. Get user's timezone
     b. Get current time in user's timezone
     c. If within quiet hours AND event is NOT critical:
        - Suppress real-time delivery
        - Route to digest queue
        - Return suppressed=True in preferences
  6. Check rate limits:
     a. Get current count for (user, channel, hour)
     b. If exceeded, queue for next period and return rate_limited=True
  7. Return resolved preferences with effective channel list

  Priority threshold check:
  - event.priority >= category.priority_threshold: send real-time
  - event.priority < category.priority_threshold: queue for digest
```

### Preference Engine Architecture

```
+------------------------------------------------------------------+
|                     Preference Engine                              |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | PreferenceManager (CRUD)                                    |  |
|  | - get_preferences(user_id) -> resolved preferences           |  |
|  | - update_preferences(user_id, updates)                      |  |
|  | - validate_preferences(prefs)                                |  |
|  | - Cache: Redis TTL 5min, invalidated on update              |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | QuietHoursEvaluator                                          |  |
|  | - is_quiet_hours(user_id, current_time) -> bool              |  |
|  | - next_quiet_hours_end(user_id) -> datetime                  |  |
|  | - bypass_preference(user_id, event_priority) -> bool         |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | RateLimiter                                                  |  |
|  | - can_send(user_id, channel_type) -> bool                    |  |
|  | - increment_counter(user_id, channel_type)                   |  |
|  | - get_remaining(user_id, channel_type) -> int                |  |
|  | - Storage: Redis sorted sets (key: rate_limit:{user}:{ch})   |  |
|  | - Expiry: auto-expire after window                           |  |
|  +------------------------------------------------------------+  |
+------------------------------------------------------------------+
```

---

## Section 7: Rule Engine

### Rule Architecture

```
NotificationRule:
  name: str
  description: str
  event_type: str (or wildcard "*" for all)
  
  conditions:
    # All conditions must match (AND logic)
    - field: "priority"
      operator: "eq" | "gte" | "lte" | "in"
      value: "critical"
    - field: "category"
      operator: "eq" | "in"
      value: ["application", "interview"]
    - field: "payload.status"
      operator: "eq" | "in"
      value: "rejected"
    - composite: "any"  # OR logic for nested conditions
      conditions:
        - field: "payload.score"
          operator: "gte"
          value: 90
        - field: "payload.score_change"
          operator: "gte"
          value: 15

  actions:
    - action_type: "send_immediate"
      channels: ["email", "telegram", "in_app"]  # or "ALL" or "PREFERRED"
      priority_boost: 0  # optional priority modifier
    - action_type: "queue_for_digest"
      digest_type: "daily" | "weekly"
      digest_category: str
    - action_type: "suppress"
    - action_type: "route_to_channel"
      channel: "telegram"
      condition: "payload.score > 95"  # additional guard
```

### Built-in Rules

```
Rule: Critical Event - Immediate All Channels
  event_type: "*"
  conditions: [{ field: "priority", operator: "eq", value: "critical" }]
  actions: [{ action_type: "send_immediate", channels: "ALL" }]

Rule: Important Event - Preferred Channel
  event_type: "*"
  conditions: [{ field: "priority", operator: "eq", value: "important" }]
  actions: [{ action_type: "send_immediate", channels: "PREFERRED" }]

Rule: Informational Event - In-App + Digest
  event_type: "*"
  conditions: [{ field: "priority", operator: "eq", value: "informational" }]
  actions: [
    { action_type: "send_immediate", channels: ["in_app"] },
    { action_type: "queue_for_digest", digest_type: "daily" }
  ]

Rule: Rejection - Always Email
  event_type: "application_status"
  conditions: [
    { field: "payload.status", operator: "eq", value: "rejected" },
    { field: "priority", operator: "eq", value: "critical" }
  ]
  actions: [
    { action_type: "send_immediate", channels: ["email", "in_app"] }
  ]

Rule: Offer - All Channels, Bypass Quiet Hours
  event_type: "offer_received"
  conditions: [{ field: "priority", operator: "eq", value: "critical" }]
  actions: [
    { action_type: "send_immediate", channels: "ALL", bypass_quiet_hours: true }
  ]

Rule: Score Improvement - Celebrate
  event_type: "ats_score_ready"
  conditions: [{ field: "payload.score_change", operator: "gte", value: 15 }]
  actions: [
    { action_type: "send_immediate", channels: "PREFERRED" },
    { action_type: "queue_for_digest", digest_type: "weekly" }
  ]
```

### Rule Engine Architecture

```
+------------------------------------------------------------------+
|                     Rule Evaluation Flow                          |
|                                                                   |
|  1. Load all rules matching event_type (including wildcards)      |
|  2. For each rule, evaluate conditions:                           |
|     a. Navigate payload using dot notation (e.g., payload.status) |
|     b. Apply operator (eq, gte, lte, in, neq)                   |
|     c. If composite (any/all): evaluate recursively              |
|     d. Short-circuit on first failure                            |
|  3. Collect all matching rules                                   |
|  4. Merge actions from all matching rules:                       |
|     a. send_immediate: union of channels (deduplicated)          |
|     b. queue_for_digest: collect digest types                    |
|     c. suppress: if ANY rule says suppress, respect it           |
|  5. Resolve action conflicts:                                    |
|     a. suppress takes precedence over all other actions          |
|     b. send_immediate AND queue_for_digest: do both               |
|  6. Return resolved actions                                      |
|                                                                   |
|  Rule storage: PostgreSQL (notification_rules table)             |
|  Rule caching: Redis, TTL 1 hour, invalidated on rule change     |
|  Rule priority: Rules evaluated in priority order (lowest number |
|    first). First matching rule's actions are primary; subsequent  |
|    rules add actions but cannot remove.                           |
+------------------------------------------------------------------+
```

---

## Section 8: Template Engine

### Template Architecture

```
Template:
  id: UUID
  name: str (unique, e.g., "email_application_submitted_v2")
  event_type: str (maps to notification event type)
  channel: str (email | telegram | discord | slack | in_app)
  locale: str (RFC 5646, default: "en-US")
  version: int (auto-incremented)
  subject: str (email subject or notification title)  # with {variable} placeholders
  body: str (template body with {variable} placeholders)
  
  # Jinja2 template support
  template_engine: str ("jinja2" | "plain")
  
  # Variables metadata for validation
  variables:
    - name: str
      type: str ("string" | "number" | "date" | "url")
      required: bool
      description: str
  
  # Metadata
  is_active: bool
  created_at: datetime
  updated_at: datetime
  change_notes: str
```

### Template Storage

```
Storage Strategy:
  - Primary: PostgreSQL (notification_templates + notification_template_versions tables)
  - Caching: Redis, TTL 1 hour, invalidated on version change
  - File fallback: templates/library/* for default templates (loaded at startup)
  - Export/import: JSON export for cross-environment migration

  Versioning:
  - Every template update creates a new version in notification_template_versions
  - Only one version per (name, locale) can be is_active=true
  - Old versions are preserved for audit and rollback
  - Templates are referenced by name during rendering; active version is used

  Template Resolution Order:
  1. User-specific template override (future)
  2. Locale-specific template (e.g., "email_application_submitted_es-US")
  3. Default locale template (e.g., "email_application_submitted_en-US")
  4. Generic template for event_type (e.g., "email_application_submitted")
  5. Fallback to hardcoded default
```

### Template Renderer

```
Template Rendering Flow:

1. Resolve template:
   a. Look up by (event_type, channel, locale) in cache
   b. Cache miss -> query PostgreSQL for active template
   c. Cache miss in DB -> load from library file fallback
   d. If no template found -> return hardcoded default text

2. Validate variables:
   a. Compare required variables against provided payload
   b. Missing required variables -> log warning, render with empty values
   c. Extra variables -> included in context (templates can ignore)

3. Render:
   a. For Jinja2 templates: compile and render with variable context
   b. For plain templates: simple {variable} replacement
   c. Sanitize output: strip unsafe HTML from email, truncate to channel limits

4. Post-process:
   a. Add tracking pixel URL to email body (open tracking)
   b. Replace links with tracking redirect URLs (click tracking)
   c. Add unsubscribe link to email footer
   d. Apply channel-specific formatting (Slack Block Kit, Discord embeds)

5. Return RenderedNotification:
   - subject: str (for email)
   - body: str (rendered content)
   - content_type: str (text/plain, text/html, application/json)
   - tracking_pixel_url: str | None
   - estimated_size: int (bytes)
```

### Localization Readiness

```
Localization Strategy (V2):
  - Locale detection: user preference -> Accept-Language header -> default
  - Template resolution includes locale in lookup key
  - Date/number formatting: locale-aware in template context
  - Translation strings: stored as separate template variable or i18n file
  - RTL support: CSS direction handling in email templates

  Template naming convention:
  {channel}_{event_type}_{locale}.{format}
  
  Examples:
  - email_application_submitted_en-US.html
  - email_application_submitted_es-ES.html
  - telegram_interview_scheduled_en-US.txt
  
  Fallback chain:
  es-MX -> es-ES -> en-US -> hardcoded default
  fr-CA -> fr-FR -> en-US -> hardcoded default
```

---

## Section 9: Email Delivery Architecture

### Architecture

```
+------------------------------------------------------------------+
|                     Email Delivery Architecture                    |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | EmailChannel                                                 |  |
|  |                                                              |  |
|  |  send(notification):                                         |  |
|  |    1. Determine delivery method:                             |  |
|  |       a. Transactional API (Listmonk/Postal) if configured    |  |
|  |       b. SMTP direct (Mailpit/dev)                           |  |
|  |       c. SMTP relay (Postfix/Exim) for production            |  |
|  |    2. Build email message:                                   |  |
|  |       - From: configurable address                           |  |
|  |       - To: user's verified email                            |  |
|  |       - Subject: from rendered template                      |  |
|  |       - Body: HTML + plain text alternative                  |  |
|  |       - Headers: Message-ID, List-Unsubscribe, X-Priority    |  |
|  |       - Tracking: pixel URL in body, redirect links          |  |
|  |    3. Send via selected method                               |  |
|  |    4. Capture result:                                        |  |
|  |       - Success: provider message_id, accepted               |  |
|  |       - Failure: error code, retryable flag                  |  |
|  |    5. Return DeliveryReceipt                                 |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Delivery Methods:                                                |
|  +------------------------------------------------------------+  |
|  | Method       | Use Case          | Open Source Tool         |  |
|  |--------------|-------------------|--------------------------|  |
|  | SMTP Direct  | Development       | Mailpit                  |  |
|  | SMTP Relay   | Production (low) | Postfix + Dovecot         |  |
|  | Transactional| Production (high)| Postal / Listmonk         |  |
|  | API          |                   |                          |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Email Types:                                                     |
|  +------------------------------------------------------------+  |
|  | Type            | Volume | Priority | Tracking              |  |
|  |-----------------|--------|----------|-----------------------|  |
|  | Transactional   | High   | Critical | Open + click + bounce |  |
|  | Digest          | Low    | Normal   | Open + click          |  |
|  | Status Update   | Medium | High     | Open                   |  |
|  | Interview/Sched | Medium | Critical | Open + click           |  |
|  | Marketing/Nurt. | Low    | Low      | Full tracking          |  |
|  +------------------------------------------------------------+  |
+------------------------------------------------------------------+
```

### Email Content Structure

```
Every email notification follows this structure:

1. Header:
   - From: Job Search OS <noreply@yourdomain.com>
   - Reply-To: support@yourdomain.com (configurable)
   - Subject: {template_subject}
   - Message-ID: <{notification_id}@yourdomain.com>
   - List-Unsubscribe: <{unsubscribe_url}>
   - X-Priority: 1 (critical), 3 (normal)

2. HTML Body:
   - Preheader text (hidden, for preview)
   - Logo/header
   - Main content (rendered template)
   - Action button (if applicable): "View Application", "Prepare for Interview"
   - Metadata: date, job title, company, status
   - Footer: unsubscribe link, contact info

3. Plain Text Alternative:
   - Same content without HTML formatting
   - Links as full URLs in parentheses

4. Tracking:
   - 1x1 transparent pixel: {tracking_base}/open/{notification_id}.png
   - All links wrapped: {tracking_base}/click/{notification_id}?url={target}
```

### Email Provider Comparison

```
| Provider | Type | Delivery | Tracking | Self-Hosted | Scale |
|----------|------|----------|----------|-------------|-------|
| Mailpit  | SMTP | Dev only | No       | Yes (Docker)| Dev   |
| Postfix  | MTA  | Direct   | No       | Yes         | Med   |
| Postal   | Full | API/SMTP | Yes      | Yes (Docker)| High  |
| Listmonk | Full | API only | Yes      | Yes (Docker)| High  |
| Maddy    | MTA  | Direct   | No       | Yes         | Med   |

Recommendation:
  - Development: Mailpit (SMTP catcher, UI to inspect emails)
  - Production (low volume, <1000/day): Postfix + Dovecot
  - Production (medium volume, <100k/day): Postal
  - Production (high volume): Listmonk (transactional API, built-in analytics)
```

### Open and Click Tracking

```
Open Tracking:
  - 1x1 transparent PNG embedded in HTML email
  - URL: {tracking_host}/open/{notification_id}.png
  - On load: log event (notification_id, timestamp, user_agent, IP)
  - Unique opens: deduplicated by notification_id per day
  - Limitations: images must be enabled, some clients block

Click Tracking:
  - All links in email wrapped with redirect
  - Original URL: {tracking_host}/click/{notification_id}?url={target}
  - On click: log event, HTTP 302 redirect to target
  - Tracks: notification_id, link_id, timestamp, user_agent

  Webhook Receivers (for provider-based tracking):
  - Bounce webhook: Provider sends bounce notification
  - Complaint webhook: User marks as spam
  - These update notification status to bounced/complained
```

---

## Section 10: Telegram Integration

### Architecture

```
+------------------------------------------------------------------+
|                     Telegram Integration                           |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | TelegramChannel                                              |  |
|  |                                                              |  |
|  |  Prerequisites:                                              |  |
|  |  - Bot created via @BotFather                                |  |
|  |  - Bot token stored in secrets                               |  |
|  |  - User links their Telegram account:                        |  |
|  |    1. User sends /start to bot                               |  |
|  |    2. Bot responds with unique link code                     |  |
|  |    3. User enters code in platform settings                  |  |
|  |    4. Bot:chat_id is stored with user_id                    |  |
|  |                                                              |  |
|  |  send(notification):                                         |  |
|  |    1. Check user has linked Telegram (chat_id exists)         |  |
|  |    2. Select message format:                                 |  |
|  |       - Short alerts: sendMessage with parse_mode=Markdown   |  |
|  |       - Rich updates: sendPhoto with caption                 |  |
|  |    3. Truncate to 4096 characters (Telegram limit)           |  |
|  |    4. Send via HTTPS POST to:                                |  |
|  |       https://api.telegram.org/bot{token}/sendMessage        |  |
|  |    5. Handle response:                                       |  |
|  |       - Success: extract message_id from response            |  |
|  |       - Rate limited (429): extract retry_after, schedule    |  |
|  |       - Bot blocked by user: mark channel as disconnected    |  |
|  |    6. Return DeliveryReceipt                                 |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Notification Types:                                              |
|  +------------------------------------------------------------+  |
|  | Type              | Format              | Example            |  |
|  |-------------------|---------------------|-------------------|  |
|  | Instant Alert     | Bold title + body   | *Offer Received!* |  |
|  |                   |                     | Senior SWE at ... |  |
|  | Application       | Status icon + text  | [applied] SWE at  |  |
|  | Update            |                     | Acme Corp - 5m ago|  |
|  | Interview Alert   | Calendar card       | *Interview Tomorrow*|  |
|  |                   |                     | Technical Screen  |  |
|  | Digest            | Formatted summary   | *Daily Digest*    |  |
|  |                   |                     | 3 apps, 1 interview|  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Rate Limiting:                                                   |
|  - Telegram Bot API: 30 messages/second (per bot, shared)         |
|  - Platform rate: 1 msg/user/sec, 30 msg/user/min                |
|  - Queue: Redis-based per-user queue with priority                |
+------------------------------------------------------------------+
```

### Message Templates

```
Telegram messages use Markdown formatting:

Instant Alert (Offer):
  *Offer Received!* 🎉
  {company_name} - {job_title}
  {salary_range}
  [View Details]({application_url})

Application Update:
  {status_emoji} *{status_text}*
  {job_title} at {company_name}
  {time_ago}
  Status: {application_status}

Interview Alert:
  *Interview Scheduled* 📅
  {company_name} - {job_title}
  Round: {round_type}
  Date: {scheduled_date}
  Time: {scheduled_time}
  [Prepare]({prep_url})

Daily Digest:
  *Daily Digest - {date}*
  Applications: {app_count}
  Interviews: {interview_count}
  Offers: {offer_count}
  ATS Score Avg: {avg_ats_score}
```

---

## Section 11: Discord and Slack Integration

### Discord Architecture

```
+------------------------------------------------------------------+
|                     Discord Integration                            |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | DiscordChannel                                               |  |
|  |                                                              |  |
|  |  Prerequisites:                                              |  |
|  |  - Create Discord Application + Bot                          |  |
|  |  - Add bot to server with webhook permissions                |  |
|  |  - Platform connects via Discord webhook URL                 |  |
|  |                                                              |  |
|  |  Two modes:                                                   |  |
|  |  1. Community Channel: shared webhook for all users          |  |
|  |     - Broadcast notifications to a Discord channel           |  |
|  |     - Use: team/community status updates                     |  |
|  |  2. Personal DM: user authorizes bot, sends to DM           |  |
|  |     - Use: personal notifications via Discord               |  |
|  |                                                              |  |
|  |  send(notification):                                         |  |
|  |    1. Determine target (community webhook or user DM)        |  |
|  |    2. Build Discord Embed or message content:                |  |
|  |       - Title (bold, link)                                   |  |
|  |       - Description (event details)                          |  |
|  |       - Fields: status, company, role, date                  |  |
|  |       - Color: green (offer), red (rejection), blue (info)   |  |
|  |       - Footer: timestamp                                    |  |
|  |    3. Truncate to 2000 characters                            |  |
|  |    4. POST to webhook URL                                    |  |
|  |    5. Handle response, return DeliveryReceipt                |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Rate Limiting:                                                   |
|  - Discord webhooks: 30 requests/minute per webhook               |
|  - Implement queue with rate limiting per webhook URL             |
|  - Exponential backoff on 429 responses                           |
+------------------------------------------------------------------+
```

### Slack Architecture

```
+------------------------------------------------------------------+
|                     Slack Integration                              |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | SlackChannel                                                 |  |
|  |                                                              |  |
|  |  Prerequisites:                                              |  |
|  |  - Create Slack App with Incoming Webhook                    |  |
|  |  - User authorizes Slack workspace connection                |  |
|  |  - Platform stores webhook URL per user                      |  |
|  |                                                              |  |
|  |  send(notification):                                         |  |
|  |    1. Load user's Slack webhook URL                          |  |
|  |    2. Build Slack message payload:                           |  |
|  |       - Block Kit format (structured, interactive)           |  |
|  |       - Header block: notification title                    |  |
|  |       - Section blocks: event details                        |  |
|  |       - Button blocks: "View in platform", "Prepare"        |  |
|  |       - Divider blocks between sections                     |  |
|  |       - Context block: timestamp + platform name            |  |
|  |    3. POST to Slack webhook URL                              |  |
|  |    4. Handle response, return DeliveryReceipt                |  |
|  |                                                              |  |
|  |  Example Block Kit payload:                                  |  |
|  |  {                                                            |  |
|  |    "blocks": [                                                |  |
|  |      { "type": "header", "text": "... Offer Received! ..." }, |  |
|  |      { "type": "section", "text": "Senior SWE at Acme..." },  |  |
|  |      { "type": "actions", "elements": [                      |  |
|  |        { "type": "button", "text": "View Details",           |  |
|  |          "url": "https://..." }                              |  |
|  |      ]}                                                       |  |
|  |    ]                                                          |  |
|  |  }                                                            |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Rate Limiting:                                                   |
|  - Slack webhooks: 1 request per second per webhook               |
|  - Circuit breaker: if 3 consecutive 429s, pause 1 minute        |
|  - Queue: FIFO per webhook URL                                   |
+------------------------------------------------------------------+
```

---

## Section 12: In-App Notification Engine

### Architecture

```
+------------------------------------------------------------------+
|                     In-App Notification Engine                     |
|                                                                   |
|  +------------------------------------------------------------+  |
|  | InAppChannel                                                 |  |
|  |                                                              |  |
|  |  send(notification):                                         |  |
|  |    1. Create notification record in PostgreSQL:               |  |
|  |       - user_id, notification_id, title, body,               |  |
|  |         category, priority, event_type, aggregate_id,        |  |
|  |         is_read=false, is_seen=false, created_at             |  |
|  |    2. Publish to user's WebSocket channel:                   |  |
|  |       - Channel: user:{user_id}:notifications                |  |
|  |       - Event: "new_notification"                           |  |
|  |       - Payload: notification_id, title, category, priority  |  |
|  |    3. Increment user's unread count in Redis:                |  |
|  |       - Key: unread_count:{user_id}                         |  |
|  |       - Set to 0 on read all, decrement on individual read   |  |
|  |    4. Return DeliveryReceipt                                 |  |
|  |       - Status: delivered (always succeeds)                  |  |
|  |       - provider_response: notification_id in DB             |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Data Model:                                                     |
|  +------------------------------------------------------------+  |
|  | in_app_notifications                                         |  |
|  | - id: UUID (PK)                                              |  |
|  | - user_id: UUID (FK, indexed)                                |  |
|  | - notification_type: str (event_type)                        |  |
|  | - title: str                                                  |  |
|  | - body: text                                                  |  |
|  | - category: str (application, interview, resume, ats, ...)   |  |
|  | - priority: str (critical, important, informational)         |  |
|  | - aggregate_id: UUID (link to related entity)               |  |
|  | - action_url: str | None (deep link to related resource)    |  |
|  | - icon: str | None (emoji or icon name)                     |  |
|  | - is_read: bool, default false                               |  |
|  | - is_seen: bool, default false (scrolled into view)          |  |
|  | - read_at: datetime | None                                   |  |
|  | - created_at: datetime                                       |  |
|  |                                                              |  |
|  | Indexes: (user_id, created_at DESC) for feed query           |  |
|  |          (user_id, is_read) for unread count                |  |
|  | Partition: by month (created_at) at scale                    |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  API Endpoints (data only, no routes):                           |
|  +------------------------------------------------------------+  |
|  | GET  /notifications?page=&limit=&category=&unread_only=     |  |
|  |   Returns paginated notification feed                        |  |
|  |   Ordered by created_at DESC                                |  |
|  |                                                              |  |
|  | GET  /notifications/unread-count                            |  |
|  |   Returns { count: N } from Redis or DB fallback            |  |
|  |                                                              |  |
|  | PATCH /notifications/{id}/read                              |  |
|  |   Mark single notification as read                          |  |
|  |   Decrement Redis unread count                              |  |
|  |                                                              |  |
|  | PATCH /notifications/read-all                               |  |
|  |   Mark all as read for user                                 |  |
|  |   Reset Redis unread count to 0                              |  |
|  |                                                              |  |
|  | DELETE /notifications/{id}                                  |  |
|  |   Soft delete (or hard delete with archival)               |  |
|  +------------------------------------------------------------+  |
+------------------------------------------------------------------+
```

### WebSocket Architecture

```
WebSocket Connection Flow:
  1. User authenticates (token in query parameter or first message)
  2. Server validates token, extracts user_id
  3. Server subscribes to Redis pub/sub channel: user:{user_id}:notifications
  4. Server sends initial unread count
  5. On new notification: server sends event over WebSocket
  6. On disconnect: cleanup subscription

  Connection Management:
  - Multiple tabs: all receive notifications (same user_id)
  - Limits: max 10 simultaneous connections per user
  - Heartbeat: ping/pong every 30 seconds
  - Timeout: disconnect after 3 missed pongs

  Redis Pub/Sub:
  - Channel: notification:user:{user_id}
  - Producer: InAppChannel.send()
  - Consumer: WebSocket manager (one per server instance)
  - Scale: Use Redis Cluster or consistent hashing for multi-instance
```

---

## Section 13: Delivery Tracking Engine

### Tracking Architecture

```
+------------------------------------------------------------------+
|                     Delivery Tracking Engine                       |
|                                                                   |
|  State Machine for each notification attempt:                     |
|                                                                   |
|  +----------+                                                     |
|  | PENDING  | --- created, not yet sent                           |
|  +----+-----+                                                     |
|       |                                                           |
|       v                                                           |
|  +----------+                                                     |
|  | ENQUEUED | --- in delivery queue, waiting to be sent           |
|  +----+-----+                                                     |
|       |                                                           |
|       v                                                           |
|  +----------+                                                     |
|  | SENDING  | --- channel adapter is executing send               |
|  +----+-----+                                                     |
|       |                                                           |
|   +---+---+                                                       |
|   |       |                                                       |
|   v       v                                                       |
|  +---+  +------+                                                  |
|  | OK |  | FAIL |                                                  |
|  +-+-+  +---+--+                                                  |
|    |       |                                                      |
|    v       v                                                      |
|  +------+  +----------+                                           |
|  | SENT |  | RETRYING | --- exponential backoff, then retry       |
|  +------+  +-----+----+                                           |
|    |             |                                                |
|    v             v                                                |
|  +------+    +----------+  +------+                               |
|  | DELI- |    | FAILED   |  | PERM- |                               |
|  | VERED |    | (trans.) |  | ANENT |                               |
|  +------+    +----------+  | FAIL  |                               |
|    |                       +------+                               |
|    v                                                              |
|  +------+                                                         |
|  | OPEN  | --- tracking pixel loaded / read receipt               |
|  +------+                                                         |
|    |                                                              |
|    v                                                              |
|  +------+                                                         |
|  | CLICK | --- user clicked a link in the notification            |
|  +------+                                                         |
|    |                                                              |
|    v                                                              |
|  +--------+                                                       |
|  | BOUNCED| --- email bounced / channel disconnected              |
|  +--------+                                                       |
|    |                                                              |
|    v                                                              |
|  +----------+                                                     |
|  | COMPLAINT| --- user reported as spam / blocked                 |
|  +----------+                                                     |
+------------------------------------------------------------------+
```

### Tracking Data Model

```
notification_deliveries:
  id: UUID (PK)
  notification_id: UUID (FK to notifications table)
  channel: str (email | telegram | discord | slack | in_app)
  recipient: str (email address, chat ID, webhook URL)
  
  # Status
  status: str (pending | enqueued | sending | sent | delivered |
               opened | clicked | failed | bounced | complained |
               permanently_failed)
  attempt_count: int (default: 0)
  max_attempts: int (default: 3)
  
  # Timing
  enqueued_at: datetime
  sending_started_at: datetime | None
  sent_at: datetime | None
  delivered_at: datetime | None
  first_opened_at: datetime | None
  first_clicked_at: datetime | None
  last_attempt_at: datetime | None
  next_retry_at: datetime | None
  
  # Provider data
  provider: str (smtp, telegram, discord, slack, in_app)
  provider_message_id: str | None (for tracking)
  provider_response: JSONB | None (raw provider response)
  
  # Error
  error_code: str | None
  error_message: str | None
  error_type: str | None (transient | permanent)
  
  # Tracking URLs
  tracking_pixel_url: str | None
  tracking_redirect_urls: JSONB | None (link_id -> target mapping)
  
  # Retirement
  is_archived: bool (default: false)
  archived_at: datetime | None

  Indexes:
  - (notification_id, channel): unique
  - (status, next_retry_at): for retry worker
  - (user_id, created_at): for user delivery history
  - (provider_message_id): for webhook callback matching
```

### Tracking Flow

```
1. Pre-send:
   - Create notification_deliveries record (status: pending)
   - Set idempotency key: sha256(notification_id + channel)

2. Enqueue:
   - Update status to enqueued
   - Set enqueued_at timestamp

3. Send attempt:
   - Update status to sending
   - Set sending_started_at
   - Call channel.send()
   - On success: update status to sent, set sent_at, provider_message_id
   - On failure: update status to failed, set error details, increment attempt_count

4. Post-send (email only):
   - Tracking pixel loaded: update status to opened, set first_opened_at
   - Tracking link clicked: update status to clicked, set first_clicked_at
   - Bounce webhook: update status to bounced, set error details
   - Complaint webhook: update status to complained

5. Retry:
   - Retry worker queries: status = 'failed' AND attempt_count < max_attempts
   - On retry: update status to enqueued, set next_retry_at
   - After max attempts: update status to permanently_failed

6. Archival:
   - Notifications older than 90 days: archive delivery records
   - Set is_archived = true, move to archive table
```

---

## Section 14: Retry and Failure Management

### Retry Strategy

```
Retry Classification:

Each failure is classified as transient or permanent:

Transient (retryable):
  - Network timeout
  - Connection refused
  - Rate limited (429)
  - Server error (5xx)
  - Temporary provider outage
  - DNS resolution failure

Permanent (non-retryable):
  - Invalid configuration (bad API key, wrong webhook URL)
  - Invalid recipient (invalid email, user blocked bot)
  - Message too large (exceeds channel limit)
  - Content policy violation
  - Authentication failure (credentials revoked)
```

### Retry Schedule

```
Exponential Backoff with Jitter:

Attempt 1: immediate (0s delay)
Attempt 2: 30 seconds + random(0, 10s)
Attempt 3: 2 minutes + random(0, 30s)
Attempt 4: 5 minutes + random(0, 60s)
Attempt 5: 15 minutes + random(0, 120s)
Attempt 6: 30 minutes + random(0, 300s)  (critical only)

After max attempts:
  - Standard events: mark as permanently_failed
  - Critical events: escalate to admin alert (if configured)
  - All events: log complete failure details for analysis

Rate Limit Handling:
  - When 429 received, extract retry_after header
  - Schedule retry at retry_after + 1 second (safety margin)
  - If rate limited consecutively > 3 times:
    - Apply circuit breaker for this channel + user combination
    - Pause: 5 minutes for first break, 15 for second, 60 for third
```

### Circuit Breaker

```
Circuit Breaker per (channel, user) pair:

States:
  CLOSED: normal operation, requests pass through
  OPEN: failures above threshold, requests fail fast
  HALF_OPEN: testing if service recovered

Thresholds:
  - Failure count: 5 consecutive failures -> OPEN
  - Timeout duration: 30s (OPEN -> HALF_OPEN)
  - Success threshold: 3 consecutive successes in HALF_OPEN -> CLOSED

Implementation:
  - Redis: key = circuit_breaker:{channel}:{user_hash}
  - Value: { state, failure_count, last_failure_at, opened_at }
  - Atomic operations: INCR + EXPIRE for failure counting
  - Check before every delivery attempt: if OPEN, skip and re-queue

Circuit Breaker Events:
  - State transitions logged to observability
  - OPEN -> admin alert if persisted > 15 minutes
  - Stuck OPEN (>1 hour, HALF_OPEN keeps failing) -> mark channel as unavailable
```

### Failure Recovery Flow

```
+------------------------------------------------------------------+
|                     Failure Recovery Flow                          |
|                                                                   |
|  1. Delivery attempt fails                                        |
|      |                                                            |
|      v                                                            |
|  2. Classify error: transient or permanent?                      |
|      |                    |                                       |
|      v                    v                                       |
|  3a. Transient          3b. Permanent:                           |
|      |                     - Record error details                 |
|      v                     - Update status: permanently_failed    |
|  4. Check circuit breaker:  - Log for admin review               |
|     is channel open?        - If critical: trigger alert          |
|      |                    |                                       |
|      v                    v                                       |
|  5a. Open circuit:      5b. Closed circuit:                      |
|     - Update status:       - Increment attempt_count              |
|       failed (breaker)     - Calculate backoff delay             |
|     - Schedule retry      - Update next_retry_at                 |
|       after circuit        - Set status: enqueued                |
|       reset time                                                  |
|      |                    |                                       |
|      +---------+----------+                                       |
|                |                                                  |
|                v                                                  |
|  6. If attempt_count >= max_attempts:                            |
|     - Mark permanently_failed                                     |
|     - Log failure analysis data                                   |
|     - If critical: send platform alert                            |
+------------------------------------------------------------------+
```

---

## Section 15: Digest Engine

### Architecture

```
+------------------------------------------------------------------+
|                     Digest Engine                                  |
|                                                                   |
|  Purpose: Aggregate multiple notification events into a single    |
|  periodic summary message instead of sending individually.        |
|                                                                   |
|  Digest Types:                                                    |
|  +------------------------------------------------------------+  |
|  | Type      | Frequency | Content                             |  |
|  |-----------|-----------|-------------------------------------|  |
|  | Daily     | Every day | Events from past 24 hours          |  |
|  |           | 08:00     | (user's local time)                 |  |
|  | Weekly    | Every Mon | Events from past 7 days             |  |
|  |           | 09:00     |                                     |  |
|  | Career    | Monthly   | Long-term metrics and trends        |  |
|  | Summary   | 1st       | (delegated to Analytics engine)     |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Digest Event Collection:                                         |
|  +------------------------------------------------------------+  |
|  | When a notification event is classified as "digest-only"    |  |
|  | or the user has "digest" frequency for this category:       |  |
|  |                                                              |  |
|  |  1. Instead of sending, append to digest_event_store:       |  |
|  |     - event_id, user_id, event_type, payload, timestamp     |  |
|  |     - digest_type: daily/weekly                             |  |
|  |     - bucket: YYYY-MM-DD (for daily), YYYY-Www (for weekly)|  |
|  |  2. Redis sorted set: digest_events:{user_id}:{digest_type}  |  |
|  |  3. Keyed by event_id for deduplication                      |  |
|  |                                                              |  |
|  |  Storage: PostgreSQL (digest_events table)                   |  |
|  |  Retention: events purged after digest is sent               |  |
|  +------------------------------------------------------------+  |
+------------------------------------------------------------------+
```

### Digest Generation Flow

```
1. Trigger: scheduled cron job (per timezone batch)
   a. Query all users whose digest time matches current time
   b. Batch size: 1000 users per batch
   c. Process batches in parallel (up to 10 concurrent)

2. For each user:
   a. Load pending digest events from digest_event_store
   b. If no events, skip (don't send empty digest)
   c. Categorize events by event_type:
      - Application events: { submitted: N, status_changes: [...], interviews: N }
      - Interview events: { scheduled: N, completed: N, offers: N, rejections: N }
      - Resume/ATS events: { optimizations: N, score_avg: N }
      - Career events: { insights: N, recommendations: N }

3. Render digest:
   a. Select digest template (daily or weekly) for channel
   b. Build context: categorized events, metrics, summary stats
   c. Render subject: "Your Daily Job Search Summary - {date}"
   d. Render body: categorized event list + key metrics

4. Send digest:
   a. Create single notification with digest payload
   b. Route to channels that support digests (email, in_app)
   c. Track as single delivery (not per-event)

5. Cleanup:
   a. Delete processed digest events
   b. Log digest generation metrics (events_aggregated, size, time)
```

### Digest Template Structure

```
Daily Digest (Email):
  Subject: Your Daily Job Search Summary - April 15, 2026

  [Header]
  Good morning! Here's what happened yesterday:

  [Summary Stats]
  +------------------+-------+
  | Applications     |     5 |
  | Interviews       |     2 |
  | Offers           |     1 |
  | Rejections       |     1 |
  | Avg ATS Score    |    84 |
  +------------------+-------+

  [Applications Submitted]
  - Senior SWE at Acme Corp        | ATS: 92
  - Frontend Eng at Beta Inc       | ATS: 78
  - Full Stack at Gamma Labs       | ATS: 88

  [Interview Updates]
  - Tech Screen at Acme Corp       | Tomorrow at 2pm
  - On-site at Delta Systems       | Completed - pending feedback

  [Offers & Rejections]
  - Offer: Senior SWE at Acme Corp  | $180k + equity   ← CONGRATULATIONS!
  - Rejected: Staff SWE at Echo Inc | No feedback provided

  [ATS Performance]
  - Average ATS Score: 84 (up 3 points from yesterday)
  - Best Resume: v3_targeted (avg 91)

  [Action Items]
  - Prepare for Acme Corp interview tomorrow
  - Review Beta Inc job description (ATS: 78 - room for improvement)
  - Update resume with Kubernetes experience (80% of this week's JDs request it)

  [CLOSING]
  Reply to this email to update preferences | Unsubscribe
```

---

## Section 16: Observability

### Metrics Architecture

```
+------------------------------------------------------------------+
|                     Notification Metrics                          |
|                                                                   |
|  Delivery Metrics (Counter):                                      |
|  +------------------------------------------------------------+  |
|  | Metric                          | Labels                     |  |
|  |---------------------------------|----------------------------|  |
|  | notifications_created_total     | event_type, category       |  |
|  | notifications_enqueued_total    | channel, priority          |  |
|  | notifications_sent_total        | channel, provider          |  |
|  | notifications_delivered_total   | channel                    |  |
|  | notifications_opened_total      | channel                    |  |
|  | notifications_clicked_total     | channel                    |  |
|  | notifications_failed_total      | channel, error_type        |  |
|  | notifications_bounced_total     | channel                    |  |
|  | notifications_complained_total  | channel                    |  |
|  | notifications_suppressed_total  | reason (quiet_hours,       |  |
|  |                                  |          rate_limit,      |  |
|  |                                  |          preference,      |  |
|  |                                  |          dedup)           |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Rate Metrics (Histogram/Gauge):                                  |
|  +------------------------------------------------------------+  |
|  | Metric                          | Labels                     |  |
|  |---------------------------------|----------------------------|  |
|  | notification_delivery_latency_ms| channel, priority          |  |
|  | notification_pipeline_latency_ms| event_type                 |  |
|  | notification_queue_depth        | channel, priority          |  |
|  | channel_health_status           | channel (1=up, 0=down)    |  |
|  | channel_rate_limit_remaining    | channel, user_hash         |  |
|  | circuit_breaker_state           | channel (0=closed,         |  |
|  |                                  |          1=open,          |  |
|  |                                  |          2=half_open)     |  |
|  | digest_events_aggregated        | digest_type               |  |
|  | digest_generation_duration_ms   | digest_type               |  |
|  +------------------------------------------------------------+  |
|                                                                   |
|  Business Metrics:                                                 |
|  +------------------------------------------------------------+  |
|  | Metric                          | Definition                 |  |
|  |---------------------------------|----------------------------|  |
|  | Open Rate                       | unique_opens / delivered   |  |
|  | Click Rate                      | unique_clicks / delivered  |  |
|  | Bounce Rate                     | bounced / sent             |  |
|  | Complaint Rate                  | complained / sent          |  |
|  | Delivery Success Rate           | delivered / attempted      |  |
|  | Delivery Failure Rate           | failed / attempted         |  |
|  | Average Delivery Latency        | avg(sent - enqueued)       |  |
|  | Digest Opt-in Rate              | digest_users / total_users |  |
|  +------------------------------------------------------------+  |
+------------------------------------------------------------------+
```

### Logging

```
Structured log format for all notification events:

{
  "event": "notification_delivery",
  "notification_id": "uuid",
  "user_id": "uuid",
  "channel": "email",
  "event_type": "application_submitted",
  "priority": "important",
  "status": "sent",
  "attempt": 1,
  "latency_ms": 234,
  "provider": "smtp",
  "provider_message_id": "<abc@example.com>",
  "error": null,
  "timestamp": "2026-06-11T12:00:00Z",
  "trace_id": "uuid"
}

Key logging events:
  - notification_created
  - notification_enqueued
  - notification_sent
  - notification_delivered (tracking pixel)
  - notification_clicked
  - notification_failed
  - notification_bounced
  - notification_complained
  - notification_suppressed (with reason)
  - notification_retried
  - notification_circuit_broken
  - digest_started
  - digest_completed
  - template_not_found
  - preference_resolved
```

### Alerting Thresholds

```
| Alert | Condition | Severity |
|---|---|---|
| High failure rate | failure_rate > 5% in 5min | critical |
| Channel down | channel_health_status = 0 for >5min | critical |
| Queue backup | queue_depth > 10,000 for channel | warning |
| Low open rate | open_rate < 20% for 7 days | warning |
| High bounce rate | bounce_rate > 5% in 1 hour | warning |
| High complaint rate | complaint_rate > 0.1% in 1 day | critical |
| Digest generation slow | digest_generation > 120s | warning |
| Circuit breaker open | circuit_breaker_state = open > 15min | critical |
| Template missing | template_not_found for event_type | warning |
| Rate limit excessive | rate_limit_remaining = 0 for > 10min | warning |
```

---

## Section 17: Event Driven Integration

### Event Bus Abstraction

```
AbstractEventBus:
  """
  Interface for the underlying event bus technology.
  V1: Redis Streams (zero infrastructure, good enough for 100k users)
  V2: RabbitMQ (durable, routed, higher throughput)
  V3: Kafka (infinite retention, replay, partitioning)
  """

  async def publish(self, topic: str, event: dict) -> None: ...
  async def subscribe(self, topic: str, group: str, handler: Callable) -> None: ...
  async def acknowledge(self, topic: str, group: str, message_id: str) -> None: ...
  async def pending_count(self, topic: str, group: str) -> int: ...
  async def health(self) -> bool: ...
```

### V1: Redis Streams

```
Redis Streams Architecture:

Producer (domain services publish events):
  XADD event_streams:{event_type} * field1 val1 field2 val2 ...
  - One stream per event type (or a few streams with event_type field)
  - Max length: ~1M entries, then trimming (approximate)

Consumer (notification system reads events):
  XREADGROUP GROUP notification_workers consumer_name
    STREAMS event_streams:application_submitted >
  - Consumer group: notification_workers
  - Each worker has unique consumer name
  - Pending entries list (XPENDING) for failure recovery
  - CLAIM for reassigning unprocessed entries

Why Redis Streams for V1:
  - Zero additional infrastructure (already using Redis)
  - Consumer groups with auto-balancing
  - Pending entries with delivery retries
  - Good enough throughput for 100k users (<10k events/min)
  
Limitations (when to migrate):
  - No persistent storage beyond Redis memory
  - Stream trimming loses historical events
  - Consumer group rebalancing not as robust as Kafka
  - Throughput ceiling at ~100k events/second
```

### V2: RabbitMQ

```
RabbitMQ Architecture (future):

Exchange: topic (notifications)
  Routing key: event_type (e.g., "application.submitted")
  
Queues:
  - notifications.realtime      -> real-time delivery workers
  - notifications.digest        -> digest aggregation
  - notifications.failure       -> dead letter queue
  - notifications.tracking      -> tracking event processing

Bindings:
  - *.critical -> notifications.realtime
  - *.important -> notifications.realtime
  - *.informational -> notifications.digest, notifications.realtime (in-app only)

Dead Letter Exchange:
  - Failed messages (after max retries) -> notifications.failure
  - Failure queue has its own consumers for alerting

Advantages:
  - Persistent to disk
  - Mature, well-understood
  - Flexible routing with topic exchanges
  - Dead letter queues built-in
```

### V3: Kafka

```
Kafka Architecture (future scale):

Topics (one per event category):
  - notification.events.application
  - notification.events.interview
  - notification.events.resume
  - notification.events.ats
  - notification.events.career
  - notification.events.digest

Partitions: by user_id hash (ensures ordering per user)
  - Partition key: user_id
  - Same user's events always go to same partition
  - In-order processing per user

Consumer Groups:
  - notification-realtime: processes real-time notifications
  - notification-digest: aggregates digest events
  - notification-tracking: processes delivery receipts
  - notification-analytics: exports metrics to analytics pipeline

Retention: 7 days (sufficient for recovery)

Advantages:
  - Infinite scalability (more partitions = more consumers)
  - Ordered delivery per partition
  - Exactly-once semantics with idempotent producers
  - Long retention for replay and recovery
```

### Event Bus Decision Matrix

```
| Feature              | Redis Streams  | RabbitMQ       | Kafka           |
|----------------------|----------------|----------------|-----------------|
| Infrastructure       | None (uses     | Requires       | Requires        |
|                      | existing Redis)| RabbitMQ       | Kafka cluster   |
| Throughput           | ~100k/s        | ~1M/s          | ~10M/s          |
| Persistence          | In-memory      | Disk           | Disk            |
| Retention            | Truncated      | Configurable   | Configurable    |
| Ordering             | Per stream     | Per queue      | Per partition   |
| Consumer Groups      | Yes            | Yes            | Yes             |
| Dead Letter          | Manual         | Built-in       | Manual          |
| Routing              | No             | Exchanges      | Topics          |
| Operations           | Minimal        | Moderate       | Complex         |
| Eco-system           | Limited        | Mature         | Very mature     |
| Client library       | redis-py       | aio-pika       | aiokafka        |

Verdict:
  V1: Redis Streams (launch, 0-100k users)
  V2: RabbitMQ (100k-1M users, need persistence)
  V3: Kafka (1M+ users, need infinite scale)
```

---

## Section 18: Testing Strategy

### Testing Methodology

```
1. Template Testing:
   - Render every template with sample data
   - Verify all required variables present
   - Verify output length within channel limits
   - Verify HTML is well-formed (email)
   - Test with missing optional variables
   - Test with extreme values (very long strings, special chars)
   - Test locale fallback chain

2. Delivery Testing:
   - Unit test each channel adapter with mocked provider
   - Verify DeliveryReceipt structure
   - Test error classification (transient vs permanent)
   - Test rate limiting logic
   - Test idempotency (same notification sent twice -> one delivery)

3. Retry Testing:
   - Test exponential backoff calculation
   - Test circuit breaker states (closed -> open -> half-open -> closed)
   - Test max retries exhaustion
   - Test concurrent retry handling (two workers same notification)

4. Preference Testing:
   - Test preference resolution with cascade (global -> category -> channel)
   - Test quiet hours suppression
   - Test quiet hours bypass for critical events
   - Test rate limit enforcement
   - Test priority threshold filtering
   - Test digest routing for low-priority events

5. Pipeline Testing:
   - Test full pipeline: event -> filter -> rule -> route -> render -> queue
   - Test event mapping: every domain event -> correct notification type
   - Test rule evaluation with multiple matching rules
   - Test action conflict resolution (suppress vs send)
   - Test deduplication within time window

6. Regression Testing:
   - Run full test suite against stored baseline
   - Compare: delivery counts, error rates, template outputs
   - Alert on: new delivery failures, changed error classifications

7. Integration Testing:
   - End-to-end: publish domain event -> notification delivered
   - Test with Mailpit (email), test Telegram bot, test Discord webhook
   - Verify delivery tracking events recorded correctly
```

### Test Fixtures

```
Test fixtures should include:

1. Sample Events:
   - One event for each notification event type (Section 4)
   - Events with all optional fields
   - Events with missing optional fields
   - Events with extreme payload sizes
   - Events with special characters and Unicode

2. Sample Templates:
   - One template per (event_type, channel) combination
   - Templates with all variable types
   - Templates with missing variables (for error testing)
   - Templates with Jinja2 syntax variations

3. Sample Preferences:
   - User with all channels enabled
   - User with only in-app enabled
   - User with quiet hours active
   - User with digest-only for all categories
   - User with rate limit exceeded
   - User with no preferences set (should use defaults)

4. Channel Mocks:
   - Mock email: SMTP debug server (Mailpit)
   - Mock Telegram: test bot or HTTP mock
   - Mock Discord: test webhook or HTTP mock
   - Mock Slack: test webhook or HTTP mock
   - Mock provider: httpx mock for all HTTP-based channels
```

---

## Section 19: Scalability Review

### Scale Assumptions

```
Assumptions at 100k users:

- 100,000 active users
- Average 5 notifications per user per day
- 500,000 notifications/day (real-time)
- 100,000 digest notifications/day
- 600,000 total daily notifications
- ~7 notifications/second average
- ~50 notifications/second peak (business hours)
- Growth: 2x YoY

Peak events: 1000 events/minute during job search hours
Peak notification sends: 500/minute
Email sends: 300/day (transactional + digest)
```

### Queue Scaling

```
| Queue          | Depth (avg) | Depth (peak) | Processing Rate |
|----------------|-------------|--------------|-----------------|
| Real-time      | 100         | 5,000        | 100/s           |
| Digest         | 10,000      | 50,000       | 10/s            |
| Retry          | 50          | 500          | 5/s             |
| Tracking       | 200         | 1,000        | 50/s            |

Worker Scaling:
  - Real-time: 4 workers (each handles all channels)
  - Email: 2 workers (SMTP throughput: ~10/s per worker)
  - Telegram: 1 worker (rate limited to 30/s bot-wide)
  - Discord: 1 worker (rate limited to 30/min per webhook)
  - Slack: 1 worker (rate limited to 1/s per webhook)
  - In-App: 2 workers (limited by DB write throughput)
  - Digest: 2 workers (CPU-bound: template rendering)
  - Tracking: 1 worker (lightweight event processing)
```

### Storage Scaling

```
| Table                    | Size (6mo)  | Size (2yr)  | Strategy          |
|--------------------------|-------------|-------------|-------------------|
| notifications            | 110M rows   | 440M rows   | Partition by month|
| notification_deliveries  | 330M rows   | 1.3B rows   | Partition by month|
| notification_templates   | 500 rows    | 2000 rows   | Small, no scaling |
| notification_rules       | 100 rows    | 400 rows    | Small, no scaling |
| digest_events            | 10M rows    | 40M rows    | TTL 7 days        |
| in_app_notifications     | 110M rows   | 440M rows   | Partition by month|

Partitioning Strategy:
  - notifications: BY RANGE (created_at), monthly partitions
  - notification_deliveries: BY RANGE (created_at), monthly partitions
  - in_app_notifications: BY RANGE (created_at), monthly partitions with user_id sub-partition
  - digest_events: TTL-based, no partitioning needed

Indexes:
  - notifications: (user_id, created_at DESC)
  - notification_deliveries: (status, next_retry_at), (provider_message_id)
  - in_app_notifications: (user_id, created_at DESC), (user_id, is_read)

Redis Memory:
  - Rate limit counters: ~100MB at 100k users
  - Delivery queue: ~50MB
  - Cache (templates, preferences): ~200MB
  - WebSocket presence: ~10MB
  - Total Redis: ~500MB (easily fits in a small instance)
```

### Bottlenecks and Mitigations

```
| Bottleneck                    | Impact              | Mitigation                  |
|-------------------------------|---------------------|-----------------------------|
| SMTP delivery speed           | Email latency       | Multiple SMTP connections,  |
|                               |                     | transactional API (Postal)  |
| Template rendering CPU        | Digest generation   | Pre-compile templates,      |
|                               |                     | cache rendered results      |
| In-app notification DB writes | Feed latency        | Batch writes, async insert  |
| Telegram bot rate limits      | Telegram latency    | Queue with priority,        |
|                               |                     | user-level rate limiting    |
| Redis memory (rate limiters)  | Rate limit accuracy | Key expiry, approximate     |
|                               |                     | counting (HyperLogLog)      |
| Email open tracking pixel     | Open rate accuracy  | Cache pixel responses,      |
|                               |                     | async DB updates            |
| WebSocket connections (in-app)| Server memory       | Horizontal scaling with     |
|                               |                     | Redis pub/sub gateway       |
```

### V2 Scaling Path

```
100k -> 500k Users:

1. Migrate from Redis Streams to RabbitMQ
   - Persistent queues for reliability
   - Better routing for event categories
   - Dead letter queues for failed messages

2. Add dedicated email service (Postal)
   - Separate SMTP infrastructure
   - Built-in bounce handling and delivery analytics
   - Webhook-based delivery tracking

3. Partition in_app_notifications by user_id hash
   - 16 partitions for even distribution
   - Each partition maintained independently

4. Add Redis Cluster for rate limiter data
   - Distribute rate limit counters across nodes
   - Better memory utilization

500k -> 1M+ Users:

1. Migrate to Kafka for event bus
   - Partition by user_id for ordered delivery
   - Long retention for replay

2. Separate channel services into microservices
   - Email Service (dedicated)
   - Push Notification Service (dedicated)
   - In-App Notification Service

3. Add ClickHouse for notification analytics
   - Replace PostgreSQL for delivery analytics queries
   - Real-time dashboards for delivery metrics

4. WebSocket gateway with sticky sessions
   - Consistent hashing for WebSocket-to-server mapping
   - Redis pub/sub for cross-server notification broadcast
```

---

## Section 20: Open Source Tooling

### Tool Comparison

```
| Tool       | Category           | Strengths                      | Weaknesses                 | When to Use                    |
|------------|--------------------|--------------------------------|----------------------------|--------------------------------|
| Redis      | Queue + Cache      | Zero infra, fast, streams      | In-memory, no persistence  | V1: queue, rate limiter, cache |
|            |                    | pub/sub, rate limiter          |                            |                                |
| RabbitMQ   | Message Queue      | Persistent, routed, mature     | Requires server            | V2: reliable event bus         |
| NATS       | Message Queue      | Ultra-fast, simple, cloud-native| No persistence, no routing | V2+: high-throughput messaging |
| Apprise    | Notification Lib   | 100+ providers, simple API     | No delivery tracking      | V1: multi-channel fallback     |
| Mailpit    | Email (dev)        | SMTP catcher, UI, Docker       | Dev only                   | Development email testing      |
| Postal     | Email (prod)       | Full delivery, tracking, API   | Heavy (requires MySQL)     | Production email (medium)      |
| Listmonk   | Email (prod)       | Fast, built-in analytics       | Transactional + campaign   | Production email (high volume) |
| Postfix    | MTA                | Battle-tested, lightweight     | No API, no analytics       | Production SMTP relay          |
| Maddy      | MTA                | Modern, simple, Docker         | Less mature than Postfix   | Alternative to Postfix         |
```

### Recommended Stack

```
Development:
  - Redis (queue, cache, rate limiter)
  - Mailpit (email catcher)
  - Apprise (rapid multi-channel prototyping)
  - All channels: test bots/webhooks

Production V1 (0-100k users):
  - Redis Streams (event bus, queue, rate limiter)
  - Redis Cache (templates, preferences)
  - Postfix or Maddy (SMTP relay for email)
  - Apprise or custom adapters (Telegram, Discord, Slack)
  - PostgreSQL (notifications, tracking, templates)

Production V2 (100k-500k users):
  - RabbitMQ (event bus)
  - Redis Cluster (cache, rate limiter)
  - Postal (email delivery)
  - Custom adapters (Telegram, Discord, Slack)
  - PostgreSQL partitioned (notifications, tracking)

Production V3 (500k-1M+ users):
  - Kafka (event bus)
  - Redis Cluster (cache, rate limiter)
  - Listmonk (email delivery at scale)
  - Custom adapters
  - ClickHouse (delivery analytics)
```

### Apprise Integration

```
Apprise is the recommended notification library for V1:

  pip install apprise

  Advantages:
  - 100+ notification services supported
  - Simple URL-based configuration
  - Supports Email, Telegram, Discord, Slack, and many more
  - Easy to test and prototype

  Disadvantages (why not use long-term):
  - No delivery tracking
  - No template rendering
  - No rate limiting
  - No retry management
  - Blocking API (needs async wrapper)

  V1 Usage:
  - Use Apprise for Telegram, Discord, Slack delivery
  - Wrap in async executor for non-blocking operation
  - Add delivery tracking layer (record send, capture response)
  - Replace with custom adapters in V2 for full control
```

---

## Section 21: Final Recommendations

### Architecture Decisions

| Decision | Rationale |
|---|---|
| Redis Streams for V1 event bus | Zero additional infrastructure. Sufficient for 100k users. Easy migration path. |
| PostgreSQL for notification storage | Single database, reduced operational complexity. Partition at scale. |
| Template engine with Jinja2 | Industry standard, well-known, safe sandbox. Rich variable support. |
| Channel adapters as pluggable classes | Clean abstraction. Each channel is independent, testable, replaceable. |
| Apprise as V1 library fallback | Rapid multi-channel support. Replace with custom adapters as needed. |
| Preference engine with cascading resolution | Granular control: global defaults, category overrides, channel settings. |
| Rule engine with composable conditions | Flexible, extensible. Rules are data, not code. |
| Exponential backoff with jitter | Prevents thundering herd on retry. Proven pattern for distributed systems. |
| Circuit breaker per (channel, user) | Isolates failing channels without affecting other users or channels. |
| Digest engine as separate pipeline | Decouples real-time from batch. Digest failures don't affect real-time. |
| Open/click tracking via pixel + redirect | Industry standard for email tracking. No dependency on ESP. |
| Structured logging + Prometheus metrics | Standard observability stack. Easy integration with existing monitoring. |

### Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Email delivery failure (bounce) | Medium | High | Bounce detection, webhook handling, auto-disable invalid emails |
| Telegram bot rate limited | Medium | Medium | Queue-based delivery, retry with backoff, user-level rate limiting |
| Redis Stream data loss (restart) | Low | Medium | Stream persistence (RDB/AOF), consumer group recovery |
| Template rendering error | Low | Medium | Pre-compile at deploy, fallback templates, validation in CI |
| User blocks notification channel | Medium | Low | Detect block on send, notify user, disable channel |
| Preference misconfiguration | Low | Medium | Validate on save, default to sensible values, always allow critical |
| WebSocket connection storm | Low | High | Connection limits, heartbeat, gradual reconnect with jitter |
| Digest generation CPU spike | Medium | Low | Batch processing, concurrency limits, timeout per user |
| SMTP server unavailability | Medium | High | Multiple SMTP relays, queue for retry, failover to backup |
| PII in notification payloads | Low | Critical | Schema validation, audit logging, never include raw secrets |

### Production Checklist

**Pre-deployment:**
- [ ] All channel adapters tested with real provider (Mailpit for email, test bots for chat)
- [ ] Template rendering validated for all (event_type, channel) combinations
- [ ] Preference engine tested with all edge cases (empty, partial, conflicting)
- [ ] Rule engine verified with all notification event types
- [ ] Retry strategy tested with simulated failures
- [ ] Circuit breaker tested with mocked provider outages
- [ ] Digest engine tested with various event volumes
- [ ] Redis Stream consumer group configured with correct delivery semantics
- [ ] Email SPF, DKIM, DMARC records configured
- [ ] Email bounce and complaint webhooks configured
- [ ] Tracking pixel and redirect URLs configured with correct base URL
- [ ] Rate limits configured per channel with documented defaults
- [ ] Prometheus metrics integrated with monitoring stack
- [ ] Structured logging format finalized
- [ ] All secrets stored in secrets manager (not env files)

**Monitoring (post-deployment):**
- [ ] Delivery success rate > 99%
- [ ] Real-time delivery latency < 10s P95
- [ ] Digest generation time < 60s P95
- [ ] Open rate > 40%
- [ ] Bounce rate < 3%
- [ ] Complaint rate < 0.1%
- [ ] Queue depth never exceeds 10,000
- [ ] Circuit breaker never stuck open > 15min
- [ ] Template rendering error rate < 0.01%
- [ ] Rate limit exceeded rate < 1% of sends

**Capacity Planning:**
- [ ] PostgreSQL notification storage at 60% of monthly partition size
- [ ] Redis memory usage below 75%
- [ ] SMTP connection pool utilization below 80%
- [ ] Digest worker CPU below 70%
- [ ] WebSocket connections per instance below 10,000

### Future Improvements

| Improvement | When | Impact |
|---|---|---|
| RabbitMQ migration | >50k events/day | Durable event bus, better routing, dead letters |
| Postal/Listmonk for email | >1000 emails/day | Delivery analytics, open/click tracking, bounce handling |
| Push notifications (APNs/FCM) | Mobile app launch | Direct mobile engagement |
| Kafka migration | >500k events/day | Infinite scale, replay, ordered partitions |
| AI-powered send-time optimization | >100k users | Optimal delivery time per user |
| Multi-language template support | International users | Localized notifications |
| A/B testing for notification content | >50k users | Optimized open rates |
| Notification preference recommendations | >6 months data | Suggest better notification settings |
| Cross-user benchmarks ("you vs peers") | >10k active users | Comparative delivery metrics |
| ClickHouse for delivery analytics | >1B delivery records | Real-time delivery dashboards |
