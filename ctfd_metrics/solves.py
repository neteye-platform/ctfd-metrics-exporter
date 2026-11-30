import calendar

from CTFd.models import Challenges, Solves, db
from CTFd.utils.modes import get_model
from CTFd.utils.scores import get_standings
from prometheus_client.core import GaugeMetricFamily

from .common import players, top_accounts


def solve_metrics():
    model = get_model()

    solves = (
        db.session.query(
            Solves.account_id,
            model.name,
            Solves.challenge_id,
            Challenges.name,
            Challenges.category,
            Solves.date,
        )
        .join(model, Solves.account_id == model.id)
        .join(Challenges, Solves.challenge_id == Challenges.id)
        .filter(*players(model))
        .order_by(Solves.account_id, Solves.challenge_id)
        .all()
    )

    # Same cap, and same accounts, as ctfd_account_score
    limit = top_accounts()
    if limit is not None:
        standings = [
            row
            for row in get_standings(admin=True)
            if not row.hidden and not row.banned
        ]
        top = {row.account_id for row in standings[:limit]}
        solves = [row for row in solves if row[0] in top]

    solved = GaugeMetricFamily(
        "ctfd_account_solve_timestamp_seconds",
        "When a player account solved a challenge, as a unix timestamp.",
        labels=["account_id", "account", "challenge_id", "challenge", "category"],
    )

    for account_id, account, challenge_id, challenge, category, date in solves:
        solved.add_metric(
            [
                str(account_id),
                account or "",
                str(challenge_id),
                challenge or "",
                category or "",
            ],
            # CTFd stores naive UTC datetimes
            calendar.timegm(date.utctimetuple()),
        )

    return [solved]
