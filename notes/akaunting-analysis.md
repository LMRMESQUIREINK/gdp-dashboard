# Analysis: `akaunting/akaunting`

Source: a bare GitHub repo link, `github.com/akaunting/akaunting`, no
accompanying instruction — per this project's established convention,
the bare link itself is this round's instruction. Cloned fresh
(`git clone --depth 1`), commit `67a1b70` (2026-12-16).

## What it is

Akaunting is a real, mature, actively-maintained Laravel accounting
app for small businesses and freelancers ("Online accounting software
built with Laravel") — PHP 8.2+, Laravel, VueJS, Tailwind, a RESTful
API, and a module/"App Store" system (`akaunting/module`). `composer.json`
declares `"license": "BUSL-1.1"`.

## Finding 1: the "free" framing hides a real, specific production cap

`README.md` states plainly: "Akaunting is released under the
[BSL license](LICENSE.txt)," with `manifest.json` separately describing
it as "Free invoicing and accounting software for small businesses and
freelancers." Neither mentions what the real `LICENSE.txt` (Business
Source License 1.1, the genuine MariaDB-trademarked BUSL template with
Akaunting's own Additional Use Grant) actually says: production use is
permitted only "provided you do not... [u]se the Licensed Work with a
total of more than two users or one company or one thousand invoices,"
may not be used to white-label/rebrand a commercial product, and may
not be used to run a third-party "Accounting Service." The Change Date
is four years from each version's own publication, converting to
GPLv3 at that point.

Taken at face value, a reader meets this product as simply "free," one
line pointing at a license file that, read in full, is considerably
more specific and more restrictive than the word implies.

## Finding 2: the cap is enforced by a mandatory, hourly call to Akaunting's own API, failing closed

Read directly, not guessed from the license text:

- `App\Jobs\Auth\CreateUser::authorize()`,
  `App\Jobs\Common\CreateCompany::authorize()`, and
  `App\Jobs\Document\CreateDocument::authorize()` (gated specifically
  to `type == 'invoice'`) all unconditionally call
  `$this->getAnyActionLimitOfPlan()` and throw `NotAllowed` if
  `! $limit->action_status`. There is no `is_cloud()` branch around
  whether this check runs at all — it fires for self-hosted and cloud
  installs alike.
- `App\Traits\Plans::getPlanLimitByType()`: when
  `config('app.installed')` is true (set to `true` by
  `App\Utilities\Installer.php` as part of the documented
  `php artisan install` step — i.e., every properly-installed
  deployment) and not running under the test suite, it calls
  `getPlanLimits()`, and on failure returns
  `action_status = false, message = "Not able to create a new $type."`
  — a **fail-closed** default.
- `getPlanLimits()`: `Cache::remember('plans.limits', 1 hour, fn () =>
  static::getResponseData('GET', 'plans/limits', ['timeout' => 10]))`.
- `App\Traits\SiteApi`: `$base_uri = 'https://api.akaunting.com/'`.
  Every request carries `Authorization: Bearer <api key>` and an
  `Information` header set to `json_encode(Info::all())`.
- `App\Utilities\Info::all()`, for a non-cloud install, sends: the
  installation's own `api_key`, server `ip` (preferring a Cloudflare-
  forwarded header), `akaunting`/`laravel`/`php`/`mysql`/`guzzle`/
  `livewire`/`omnipay` versions, **real row counts** (`Company::count()`,
  a real user count, `Document::allCompanies()->invoice()->count()`,
  a real customer count), and the full list of loaded PHP extensions.

No config flag to disable this check, or to let an air-gapped
self-hosted install operate without it, was found anywhere in the
repository. In practice: a properly-installed, self-hosted Akaunting
instance with no outbound internet access would be unable to create an
invoice, user, or company at all once its one-hour plan-limits cache
expires — the "free, self-hosted" software depends on a live,
metered, vendor-controlled network dependency to function, reporting a
real usage snapshot to the vendor on every check.

Checked `/builds/` first before building anything new for this:
`/builds/self-pitch-fact-check/check_architecture_claim()` (built from
an earlier, unrelated SARA/S.C.A.L.A. round) is exactly the right
shape — a pitch's claim checked against a separate, authoritative
source's documented real mechanism. Extended that build's own test
suite with a fourth real-world case (`TestArchitectureClaimAkaunting`)
reproducing this finding, with **zero changes to the module itself** —
confirming it generalizes across an AI-system marketing pitch and a
PHP accounting app's licensing claim without modification. 27/27 tests
pass in that build now (25 prior + 2 new).

## Finding 3 (the build): a real, well-engineered concurrency mechanism, with a real asymmetry inside it

Reading `app/Utilities/Numbers.php`, `app/Utilities/DocumentNumber.php`,
`app/Utilities/TransactionNumber.php`, `app/Jobs/Document/CreateDocument.php`,
`app/Jobs/Banking/CreateTransaction.php`, and
`app/Models/Document/Document.php::getNextAvailableDocumentNumber()`
together surfaces a genuinely careful distributed-locking + retry
mechanism for assigning sequential invoice/transaction numbers under
concurrency, cross-checked directly against the real
`tests/Feature/Common/NextNumberTest.php` (Akaunting's own test for
exactly this mechanism) to confirm every behavior claimed below rather
than assumed from reading the production code alone.

**The lock is off by default.** `config('app.numbers.lock')` reads
`env('APP_NUMBERS_LOCK', false)`, with the shipped config comment
naming Redis-like cache stores as the intended case for turning it on
— most self-hosted file/database-cache installs run the number-
assignment critical section completely unlocked.

**It fails open, three ways, and is reentrant.** No config lock → run
directly. Cache store isn't `LockProvider`-capable → run directly.
Acquisition raises or isn't free within the configured wait → caught,
run anyway. A nested call holding the same `(name, company_id)` key
from within the same logical unit of work does not wait for itself
(PHP scopes this to the current service-container instance,
effectively one request).

**The real, deliberate trade-off.** All four retry sites carry
near-identical comments: "A numbering that gives no number or one it
gave before keeps the number as it was." Confirmed directly against
`NextNumberTest::testItShouldKeepTheNumberWhenTheNumberingGivesNoNewOne`,
which stubs the *entire* number generator with a value that never
advances regardless of how many times `increaseNextNumber()` is
called (modeling a broken third-party module rebind) and asserts the
created document ends up with the **same number as an already-existing
one** — a real, intentional choice to accept a duplicate rather than
loop forever or refuse the whole creation. The same test's own exact
`increase_next()` call counts (3 for a repeated-number document, 1 for
an empty one) were traced by hand to a listener neither retry site
itself calls directly: `App\Listeners\Document\IncreaseNextDocumentNumber`
(fired on every `DocumentCreated` event, bumping the setting once more
regardless of what the retry loop already did) and its transaction
twin, `IncreaseNextTransactionNumber` — confirming the exact arithmetic
before trusting it as a spec for the build.

**The asymmetry.** `DocumentNumber` is a pure settings read with no
existence-checking and no internal loop — every retry/guard for it
lives entirely in the caller. `TransactionNumber`'s default
implementation bakes its own existence-checking loop in
(`do { next++; ...} while (exists(candidate))`) with no cycle guard of
its own, wrapped by an outer caller (`CreateTransaction::checkNumber()`)
carrying the *identical* `$tried`-based guard as the document path —
a guard that can only ever examine a value the inner call has already
returned. This isn't "Transaction hangs in ordinary use" (a correctly-
behaved, finite `exists()` terminates either shape fine); it's a real
difference in where a bounded, buggy `exists()`'s true cost becomes
observable to the caller versus silently absorbed inside the
generator, and in where an unbounded one becomes genuinely unguardable
versus structurally impossible by design.

**Built**: `/builds/sequential-numbering-guard/` — an independent
Python reimplementation of the lock (`company_lock.py`) and the
retry/asymmetry (`number_resolver.py`), proven with real multi-threaded
tests: the race reproduced with the lock off (genuine duplicates,
every run) and prevented with it on (zero duplicates across 10 real
threads, every run); fail-open proven three distinct ways; reentrancy
proven both within and across real threads via barriers, not raw
timing; the real deliberate duplicate-over-hang trade-off reproduced
exactly, including the real test's own asserted call counts; and the
observability asymmetry demonstrated with an identical, bounded,
realistic buggy-`exists()` scenario fed to both shapes. 23/23 tests
pass, stable across 5 repeated runs. One real bug caught and fixed
while building it: the first draft of the Transaction-style generator
re-tested its starting candidate before advancing (a plain `while`
instead of the real PHP's `do-while`, which always increments first),
producing one extra `exists()` call per resolution than the real
shape — caught by the test's own hand-computed expected count
disagreeing with the first run, fixed to match the source exactly.

## Deliberately not built

- A reimplementation of Akaunting's actual HTTP/Eloquent/queue layers,
  or the real `Illuminate\Cache` Redis/Memcached/database
  `LockProvider` drivers — both mechanisms above were extracted and
  rebuilt standalone, not ported wholesale.
- A fix/PR against the real repo — read-only clone access only, same
  limit as every other external-repo round in this project.
- Independent verification of whether `api.akaunting.com/plans/limits`
  is reachable or what it actually returns — this sandbox's egress
  restrictions (documented repeatedly elsewhere in this project) make
  that moot either way; the finding rests entirely on what the local
  code does when that call succeeds or fails, which needed no live
  network access to confirm.
