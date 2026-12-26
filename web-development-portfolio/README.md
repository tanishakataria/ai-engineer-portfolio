# PHP & WordPress Web Development Portfolio

Three **new AI-assisted source-code demonstrations** for a fictional service business, Harbor Studio. These are learning and portfolio projects, not commercial client work or evidence of previous professional PHP/WordPress employment. Do not deploy on the public internet without testing and hardening.

| Demo | Main technologies | Features |
|---|---|---|
| [Harbor Studio custom theme](wordpress-theme/harbor-studio/) | WordPress PHP, HTML, CSS | Responsive layouts, editable headline, logo and navigation, post templates, search, 404 |
| [Harbor Inquiries plugin](wordpress-plugin/harbor-inquiries/) | WordPress PHP, MySQL, JSON REST | Shortcode, form validation, database table, admin status workflow, protected REST routes |
| [Standalone inquiry manager](php-inquiry-manager/) | PHP 8.1+, PDO, MySQL, HTML, CSS | Form submission, password-hash login, session and CSRF checks, status management, protected JSON endpoint |

## WordPress demos

1. Set up a disposable local WordPress installation using Local, XAMPP or another supported development environment, with a test database. Back up data before making changes.
2. Copy `wordpress-theme/harbor-studio/` into `wp-content/themes/`.
3. Copy `wordpress-plugin/harbor-inquiries/` into `wp-content/plugins/`.
4. Activate Harbor Studio under Appearance → Themes and Harbor Inquiries under Plugins.
5. Create a few sample pages and posts, set a static Home page under Settings → Reading, and assign a primary menu. Configure the logo and homepage introduction with the Customizer. Add `[harbor_inquiry]` to a Contact page or the static Home page.
6. Submit a fictional inquiry; in wp-admin, open **Inquiries** and change its status to reviewed or closed.

The shortcode is intended to appear once per page. The public form uses basic nonce, honeypot and transient cooldown checks. Logged-out WordPress nonces are not authentication or a complete anti-spam system. For production, add stronger abuse prevention, privacy disclosures, configurable retention/deletion, backups and accessibility testing. No contact metadata is sent to a public remote API.

### Authenticated REST API
Use a test administrator account and an application password over HTTPS (or WordPress authenticated cookie plus REST nonce in the local admin client). Revoke the application password when done. The endpoints expose no contact fields.

```bash
# Replace the URL and admin name with your own test installation.
# curl prompts for the application password; do not commit it.
curl --user 'admin' 'https://localhost/wp-json/harbor/v1/inquiries?limit=10'
curl --user 'admin' -X PATCH -H 'Content-Type: application/json' \
  -d '{"status":"reviewed"}' 'https://localhost/wp-json/harbor/v1/inquiries/1'
```

Unauthorized users should receive a 401 or 403; unrecognized IDs should return 404; only new, reviewed or closed are valid statuses. The administrator-only endpoint uses capability checks, while admin form mutations also verify nonces.

## Standalone PHP/MySQL demo

Requires PHP 8.1+ with PDO MySQL and MySQL 8+. Create a dedicated local database and limited database user (SELECT, INSERT, UPDATE). Import the table as a database administrator, then use the limited account from the app.

```sql
CREATE DATABASE harbor CHARACTER SET utf8mb4;
-- Create a dedicated account through your MySQL admin tool and
-- grant SELECT, INSERT, UPDATE on harbor.inquiries after importing the schema.
```

```bash
# From php-inquiry-manager/
mysql -u root -p harbor < database/schema.sql
export DB_HOST=127.0.0.1
export DB_NAME=harbor
export DB_USER=harbor
read -rsp 'Database password: ' DB_PASSWORD; export DB_PASSWORD; echo
read -rsp 'Local administrator password: ' DEMO_PASSWORD; echo
export ADMIN_PASSWORD_HASH="$(printf '%s' "$DEMO_PASSWORD" | php -r 'echo password_hash(stream_get_contents(STDIN), PASSWORD_DEFAULT);')"
unset DEMO_PASSWORD
php -S 127.0.0.1:8080 -t public
```

Open http://127.0.0.1:8080, submit a fictional inquiry, sign in using your administrator password, update the status, and inspect `/?format=json`. The JSON route is administrator-only and excludes names, emails and messages. This single-administrator sample is deliberately local-only; add authentication throttling, per-user access control, HTTPS, audit logging and stronger anti-spam controls before deploying.

## Verification checklist

PHP CLI, WordPress and MySQL were not available in the authoring environment. Runtime and browser verification must be performed after installation. To lint locally from this directory:

```bash
find . -name '*.php' -print0 | xargs -0 -n 1 php -l
```

Then exercise:
- Theme desktop and mobile layout, keyboard navigation, menu, search, 404 and post content.
- Valid inquiry creation, invalid email, missing token, length limits and duplicate cooldown.
- Admin-only viewing/updating, invalid status, and denied anonymous REST access.
- Standalone manager login/logout, invalid CSRF, SQL-injection-looking input stored as text, escaped output, JSON permission check, and persistence after refresh.

No real customer records, credentials or production claims are included.
