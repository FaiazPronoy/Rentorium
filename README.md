# Rentorium

[![Tests](https://github.com/FaiazPronoy/Rentorium/actions/workflows/tests.yml/badge.svg)](https://github.com/FaiazPronoy/Rentorium/actions/workflows/tests.yml)

**A platform to rent or buy homes, offices and land in Bangladesh.**
Search listings, see them on a map, book a viewing and message the owner,
while an agent checks every listing before it goes live.

| | |
|---|---|
| **Course** | CSE471: System Analysis and Design, BRAC University |
| **Type** | Group project |
| **Made by** | Faiaz Abrar Zaman Pronoy, Sinthia Khandoker and Md. Jahirul Islam Zishan |
| **Live demo** | https://faiazpronoy.pythonanywhere.com |
| **Versions** | [v1.0, the first version, and v2.0, the rebuild](../../releases) |
| **History** | Built in Summer 2024 for the course. Rebuilt and published here in October 2026. |

| | |
|---|---|
| ![Home page](docs/home.jpg) | ![Listings on a map](docs/map.jpg) |

---

## Features

**For people looking for a place**
- Listings anywhere in Bangladesh: all 64 districts, grouped by division, and any neighbourhood the owner types
- Search by district, area, price, size, rooms, furnishing, amenities and more, with 7 sort orders
- See every result as a price pin on a map
- Swipe through a listing's photos right on its card
- See the full move-in cost for a rental, or a monthly instalment for a sale
- An income slider that suggests a rent of about a third of what you earn
- Save searches and properties, and compare up to 4 side by side
- Get told when a new listing matches a saved search
- Book a viewing on a date and time you pick
- Message the owner, and review a place after you have visited it
- Download everything you have put into the site

**For owners**
- A guided form that only asks for what each type of property needs
- Up to 8 photos with a chosen cover photo
- Upload the ownership paper privately
- A dashboard with views, saves, enquiries and visit requests
- Hide a listing, or mark it rented or sold

**For the agent**
- An approval queue with photos, details and the ownership paper on one screen
- Approve, or send back with a reason the owner can read
- Verify ownership papers, which gives the listing a "Papers checked" badge
- Risk notes in the queue: price far from the area median, a shared phone number, a copied title
- Feature a listing on the home page
- Platform stats, charts and a full decision log

**Also**
- Two-step sign in, if you want it: after your password, a 6 digit code sent to your email
- Notifications for every booking, message and decision
- Light and dark mode
- Works on phones

---

## Built with

| Part | Tools |
|---|---|
| Backend | Python, Django 5 |
| Database | SQLite |
| Frontend | Django templates, hand-written CSS and plain JavaScript (no framework) |
| Map | Leaflet with OpenStreetMap |
| Images | Pillow, to resize uploads |
| Tests | Django's test runner, Playwright |

Fonts: Albert Sans, and SolaimanLipi for Bangla. Icons are inline SVG. The site reads in English and Bangla; after editing `Rentorium/locale/bn/LC_MESSAGES/django.po`, run `python tools/compile_bn.py`.

---

## Demo logins

The sign in page has a one-tap key for each person.

| Role | Email | Password |
|---|---|---|
| Agent | `agent@rentorium.test` | `Agent@2026` |
| Owner | `shahana@rentorium.test` | `Rentorium@2026` |
| Renter | `rakib@rentorium.test` | `Rentorium@2026` |

Two-step sign in stays off on the demo accounts, so they always open.

Everyone shares these accounts, so their details and passwords cannot be changed. The demo agent works on the sample listings only: real people's listings, papers, phone numbers and messages to support stay hidden, and it cannot export, suspend, edit or delete.

For Django's own admin at `/admin/`, make your own login with `python manage.py createsuperuser`. It opens through the site's sign in page, so the lock and the two-step code apply there too.

---

## Run it

You need **Python 3.10+**.

- **Windows:** double-click `RUN-Rentorium.bat`. It makes a virtual environment, installs the packages, loads the demo data and starts the server.
- **By hand:**

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cd Rentorium
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open <http://127.0.0.1:8000>. Settings come from `.env` (copy `.env.example`).

---

## Settings

Copy `Rentorium/.env.example` to `Rentorium/.env` (the launcher does this for you). The `.env` file is never committed.

| Variable | What it is |
|---|---|
| `DJANGO_SECRET_KEY` | Django's secret key. With DEBUG off the site refuses to start on the placeholder. |
| `DJANGO_DEBUG` | Off unless set to `True`, so a server that misses it stays safe |
| `DJANGO_ALLOWED_HOSTS` | Host names the site answers to |
| `DJANGO_SSL_REDIRECT` | Send HTTP to HTTPS when DEBUG is off (default on) |
| `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` and the rest | Optional. The Gmail address and app password that send password resets and two-step codes. Left empty, mail is printed to the console. |

---

## Tests

- `python manage.py test` runs **324 tests**
- They cover search, bookings, messages, two-step sign in, who can edit or delete what, and who can see ownership papers
- `tools/browser_checks.py` opens every page in light and dark mode and checks contrast and phone width

---

## Project structure

```
Rentorium/
  property/        listings, search, map, bookings, reviews
  authentication/  sign up, sign in, profiles, demo data
  agents/          the agent's approval queue and stats
  pages/           home, about, contact and FAQ pages
  templates/       the HTML pages
  static/          CSS, JavaScript and photos
tools/             browser checks
```

---

## Engineering docs

Architecture, data model, security, testing and a viva guide are in [docs/engineering](docs/engineering).

---

## Photos

Every photo is CC0 (free to use), from [StockSnap](https://stocksnap.io),
[rawpixel](https://www.rawpixel.com/category/53/public-domain) and
[Wikimedia Commons](https://commons.wikimedia.org), found through
[Openverse](https://openverse.org). The two Motijheel photos are
"Motijheel Commercial Area 1" and "2" on Wikimedia Commons.

---

## Team

Faiaz led the team: he turned the course's system analysis into the data
model, gave each member a part of the site, and reviewed and merged their work.

- **Faiaz Abrar Zaman Pronoy**, lead developer
  - The data model and the listing workflow from draft to live
  - Search, filters and sort orders, and the map view
  - The agent's approval queue, ownership paper checks and decision log
  - Who can see and change what, the test suite and the live deploy
- **Sinthia Khandoker**
  - Viewing bookings and the owner dashboard
  - Reviews, saved properties and the compare page
- **Md. Jahirul Islam Zishan**
  - Messages and notifications
  - The home, about and contact pages

## Licence

Copyright 2024-2026 Faiaz Abrar Zaman Pronoy, Sinthia Khandoker and Md. Jahirul Islam Zishan. All rights reserved.
You may read the code and run it to try it out. You may not copy it, hand it in
as your own work, or publish it. See [LICENSE](LICENSE).
