# ReplyFlow

ReplyFlow helps an individual Outlook user keep up with correspondence. It can prepare drafts for approval or answer on the owner's behalf. Users can bring their own instructions, mute senders, find earlier messages and summarise a thread.

**[Read the assignment](REVIEW.md)** · [Service handbook](docs/service.md) · [AWS module](infrastructure/)

## Repository

| Directory | Contents |
| --- | --- |
| backend | Python application, SQL migrations, recordings and contract tests |
| frontend | React dashboard and API client |
| infrastructure | Terraform for the application team's portion of the pilot |

Everything here is fictional. A Git checkout contains everything you need for the review. You do not need a Microsoft account, a model API, AWS credentials or a running service.

## Optional local checks

The recorded service adapters operate on fictional .example identities. Use only test data. Never deploy this snapshot or connect it to a real account. For a local check in an isolated Python 3.12 environment with the backend dependencies already available, run the following from the project root.

~~~sh
cd backend
python -m unittest discover -s tests -v
~~~

Tests use temporary SQLite databases. The platform's PostgreSQL service uses the same migrations. The frontend is included for review. Building the container or installing packages is unnecessary.
