# Gamified Ticketing System

A personal task manager built like an IT service desk. I raise my own tickets, each ticket gets an SLA deadline based on its priority, and I earn points for how fast and how well I finish the work.

It started as a plain to-do list. That felt too simple and too common, so I rebuilt the idea around how a real service desk works: tickets, SLAs, hold states, work notes and an audit trail, all modelled on my experience using ServiceNow during an IT support internship.

## Screenshots

| Queue | Raise a ticket |
|---|---|
| ![Queue](docs/screenshots/queue.png) | ![Create](docs/screenshots/create.png) |

| Ticket in progress | Closed ticket |
|---|---|
| ![In progress](docs/screenshots/in-progress.png) | ![Closed](docs/screenshots/closed.png) |

## How it works

1. **Raise a ticket** with a title, a priority and one or more acceptance criteria. The deadline is set automatically from the priority.
2. **Start it**, log work notes as you go, and finish it.
3. **Review it.** At closing you tick which acceptance criteria you actually met.
4. **Earn points** based on priority, quality and speed. Points build up into levels, from L1 Trainee to L4 Engineer.

### Priority and SLA

| Priority | SLA window | Base points |
|---|---|---|
| Critical | 4 hours | 80 |
| High | 24 hours | 40 |
| Medium | 72 hours | 20 |
| Low | 168 hours | 10 |

### Scoring

`points = base points × quality × speed`

- **Quality** is the share of acceptance criteria met at closing.
- **Speed** gives up to +50% for finishing with time to spare, and halves the points if the deadline was missed. Under 2 minutes of real work earns no speed bonus.
- Levels: L1 Trainee (0 pts), L2 Analyst (100), L3 Specialist (400), L4 Engineer (1000).

### Real-world exceptions

Some tickets really do take longer, for example when a problem turns out bigger than expected or when waiting on a vendor, delivery or paperwork.

- **On Hold** pauses the clock. A reason, a note and a follow-up date are required, and the deadline moves by exactly the time held.
- **Extensions** are limited to two per ticket, each adding 50% of the original window. They need a note, cannot be requested after the deadline has passed, and each one removes half of the speed bonus.

### Integrity rules

Because I'm both the requester and the resolver, the app makes cheating inconvenient and visible:

- Tickets must move Open → In Progress → Resolved → Closed. No skipping steps.
- Resolving requires at least one work note.
- Acceptance criteria are set when the ticket is raised, so the goalposts can't move afterwards.
- Timestamps are set by the server, and status and points fields are read-only in the admin.
- Every status change is written to an automatic activity log.

These rules live in a separate service layer (`tickets/services/`) and are covered by automated tests that try to break them.

## Tech stack

Python 3.13, Django 6.1, SQLite, HTML/CSS templates.

## Getting started

```
git clone https://github.com/ramdeoines/gamified-ticketing-system.git
cd gamified-ticketing-system
python -m venv venv
venv\Scripts\Activate.ps1        # Windows PowerShell
# source venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Then open http://127.0.0.1:8000/.

To use the admin page, create a local account with `python manage.py createsuperuser`.

### Run the tests

```
python manage.py test
```

## Project structure

```
config/                  Django project settings and URLs
tickets/
├── models.py            Ticket, Criterion, Note
├── views.py             Queue, create and ticket detail pages
├── forms.py             Ticket creation form
├── services/
│   ├── sla.py           Deadlines by priority, extension limits
│   ├── points.py        Scoring formula
│   ├── workflow.py      Ticket actions and the rules they enforce
│   └── stats.py         Total points and level
├── templates/tickets/   HTML pages
├── static/tickets/      CSS
└── tests.py             Rule and scoring tests
```

## How this was built

I built this with AI assistance and worked through it step by step: I designed the rules and the scoring around my own service desk experience, and I reviewed, tested and can explain every part of the code.

## Roadmap

- Docker setup for one-command start-up
- Analytics page built from my own ticket history (resolution times, on-hold reasons, points over time)
- Daily streaks
- Linked follow-up tickets when a small problem grows into a bigger one

## Author

Rameses Deo F. Ines, BSc Computer Science, MSc Data Science. Open to IT support, software development, and data roles.