"""Idempotent first-run CSV import for the teaching project."""
import csv
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.db import connection

DATA_DIR = Path('/code/data')


def read_csv(name):
    path = DATA_DIR / name
    with path.open('r', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def number(value):
    try:
        return int(value) if value not in (None, '') else None
    except (ValueError, TypeError):
        return None


def decimal(value):
    try:
        return Decimal(str(value)) if value not in (None, '') else None
    except (InvalidOperation, ValueError):
        return None


def boolean(value):
    return {"true": True, "false": False, "1": True, "0": False}.get(str(value).lower())


def timestamp(value):
    if value in (None, ''):
        return None
    try:
        text = str(value)
        if text.replace('.', '', 1).isdigit():
            return datetime.fromtimestamp(float(text), tz=timezone.utc)
        dt = datetime.fromisoformat(text.replace('Z', '+00:00'))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (OverflowError, ValueError, OSError):
        return None


def main():
    catalog = read_csv('steam_catalog.csv')
    review_rows = read_csv('steam_reviews.csv')
    price_rows = read_csv('steam_prices_test.csv')
    with connection() as conn, conn.cursor() as cur:
        games = {}
        for row in catalog:
            app_id = number(row.get('app_id'))
            if app_id and row.get('name'):
                games[app_id] = (
                    app_id, row['name'], row.get('developer'), row.get('publisher'),
                    row.get('owners_estimate'), row.get('source') or 'steamspy',
                )
        cur.executemany('''
            INSERT INTO games (app_id,name,developer,publisher,owners_estimate,source)
            VALUES (%s,%s,%s,%s,%s,%s)
            ON CONFLICT (app_id) DO NOTHING
        ''', games.values())
        # Some review/price CSVs contain games absent from the catalog.
        references = {}
        for row in review_rows + price_rows:
            app_id = number(row.get('app_id'))
            if app_id:
                references[app_id] = row.get('game_name') or f'Unknown App {app_id}'
        cur.executemany('''
            INSERT INTO games (app_id,name,source) VALUES (%s,%s,'import')
            ON CONFLICT (app_id) DO NOTHING
        ''', references.items())

        reviews = {}
        for row in review_rows:
            app_id, review_id = number(row.get('app_id')), number(row.get('review_id'))
            if not app_id or not review_id:
                continue
            reviews[review_id] = (
                review_id, app_id, row.get('language'), row.get('review_text'),
                boolean(row.get('recommended')), timestamp(row.get('created_at')),
                timestamp(row.get('updated_at')), number(row.get('playtime_forever_minutes')),
                number(row.get('playtime_at_review_minutes')),
                number(row.get('helpful_votes')), number(row.get('funny_votes')),
                decimal(row.get('weighted_vote_score')),
            )
        cur.executemany('''
            INSERT INTO reviews (review_id,app_id,language,review_text,recommended,
                created_at,updated_at,playtime_forever_minutes,playtime_at_review_minutes,
                helpful_votes,funny_votes,weighted_vote_score)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ON CONFLICT (review_id) DO NOTHING
        ''', reviews.values())

        prices = {}
        for row in price_rows:
            app_id = number(row.get('app_id'))
            region = (row.get('region') or '').lower()
            when = timestamp(row.get('collected_at'))
            if not app_id or not region or when is None:
                continue
            prices[(app_id, region, when)] = (
                app_id, region, row.get('currency'), number(row.get('initial_price')),
                number(row.get('final_price')), number(row.get('discount_percent')), when,
            )
        for item in prices.values():
            cur.execute('''
                INSERT INTO game_price_history (app_id,region,currency,initial_price,
                    final_price,discount_percent,collected_at)
                SELECT %s,%s,%s,%s,%s,%s,%s
                WHERE NOT EXISTS (
                    SELECT 1 FROM game_price_history
                    WHERE app_id=%s AND region=%s AND collected_at=%s
                )
            ''', item + (item[0], item[1], item[6]))
    print(f'CSV bootstrap finished: {len(games)} catalog games, '
          f'{len(reviews)} reviews, {len(prices)} price observations', flush=True)


if __name__ == '__main__':
    main()
