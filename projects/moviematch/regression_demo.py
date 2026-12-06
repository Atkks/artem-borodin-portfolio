"""Линейная регрессия на настоящих данных TMDB, с отдельной тестовой выборкой."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from dotenv import load_dotenv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from movie_api import TMDBClient

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')


def main():
    try:
        config = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        config = {}
    client = TMDBClient(os.getenv('TMDB_TOKEN', ''), os.getenv('PUBLIC_DEMO_API', '') or config.get('public_demo_api', ''))
    # Примеры берутся из API, а не придумываются для красивой линии.
    rows = []
    seen = set()
    for page in range(1, 4):
        candidates = client.request('/discover/movie', {'language': 'ru-RU', 'sort_by': 'popularity.desc', 'vote_count.gte': 1000, 'include_adult': 'false', 'without_genres': '16', 'page': page})['results']
        for movie in candidates:
            if movie['id'] in seen:
                continue
            seen.add(movie['id'])
            details = client.details(movie['id'])
            if any(genre.get('id') == 16 for genre in details.get('genres', [])):
                continue
            budget, revenue = details.get('budget', 0), details.get('revenue', 0)
            if budget > 0 and revenue > 0:
                rows.append({'id': details['id'], 'title': details['title'], 'budget': budget, 'revenue': revenue})
            if len(rows) == 20:
                break
        if len(rows) == 20:
            break
    if len(rows) != 20:
        raise RuntimeError('Не удалось получить 20 фильмов с известными бюджетом и сборами. Повторите сбор данных позже.')
    df = pd.DataFrame(rows)
    x_train, x_test, y_train, y_test = train_test_split(df[['budget']], df['revenue'], test_size=0.25, random_state=42)
    model = LinearRegression().fit(x_train, y_train)
    baseline = DummyRegressor(strategy='mean').fit(x_train, y_train)
    predictions = model.predict(x_test)
    metrics = {
        'source': 'TMDB API', 'fetched_at_utc': datetime.now(timezone.utc).isoformat(),
        'sample_count': len(df), 'train_count': len(x_train), 'test_count': len(x_test),
        'random_state': 42, 'mae_usd_test': round(mean_absolute_error(y_test, predictions), 2),
        'baseline_mae_usd_test': round(mean_absolute_error(y_test, baseline.predict(x_test)), 2),
        'r2_test': round(r2_score(y_test, predictions), 4),
        'coefficient': float(model.coef_[0]), 'intercept': float(model.intercept_),
        'prediction_for_100m_budget_usd': round(float(model.predict(pd.DataFrame({'budget': [100_000_000]}))[0]), 2),
        'limitation': 'Small popularity-biased sample; budget alone does not explain revenue. Not a financial forecast.',
    }
    target = ROOT / 'data'
    target.mkdir(exist_ok=True)
    df.to_csv(target / 'regression_movies.csv', index=False, encoding='utf-8')
    (target / 'regression_metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
    fig, ax = plt.subplots(figsize=(8, 5), dpi=160)
    ax.scatter(x_train['budget']/1e6, y_train/1e6, label='Train', color='#3478c9', alpha=.8)
    ax.scatter(x_test['budget']/1e6, y_test/1e6, label='Test', color='#d87d27', marker='s', alpha=.9)
    grid = pd.DataFrame({'budget': np.linspace(df['budget'].min(), df['budget'].max(), 100)})
    ax.plot(grid['budget']/1e6, model.predict(grid)/1e6, color='#21466f', label='Linear regression (train only)')
    ax.set(xlabel='Budget, USD millions', ylabel='Revenue, USD millions', title='TMDB: budget and revenue')
    ax.grid(alpha=.2)
    ax.legend()
    fig.tight_layout()
    fig.savefig(target / 'regression_plot.png')
    plt.close(fig)
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
