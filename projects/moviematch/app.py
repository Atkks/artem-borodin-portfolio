"""MovieMatch — Мой киновечер. Практическая №5, выполнено с помощью Codex."""
from datetime import date
from dataclasses import replace
import json
import os
from pathlib import Path
import random

from dotenv import load_dotenv
import streamlit as st

from movie_api import (
    COMPANIES, COUNTRIES, GENRES, LANGUAGES, MOODS, Filters, GeminiClient,
    MovieMatchError, TMDBClient, explain, poster_url, rank_movies, trailer_url,
)

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
try:
    CONFIG = json.loads((ROOT / 'config.json').read_text(encoding='utf-8'))
except (OSError, ValueError):
    CONFIG = {}
TOKEN = os.getenv('TMDB_TOKEN', '')
AI_KEY = os.getenv('GEMINI_API_KEY', '')
MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.5-flash-lite')
GATEWAY = os.getenv('PUBLIC_DEMO_API', '') or CONFIG.get('public_demo_api', '')

st.set_page_config(page_title='MovieMatch — Мой киновечер', page_icon='🎬', layout='wide')
st.markdown('''<style>
    h1{letter-spacing:-.04em}
    [data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px}
    [data-testid="stImage"] img{border-radius:11px}div.stButton>button[kind="primary"]{background:#3478c9;border-color:#3478c9}
    .eyebrow{font-size:13px;font-weight:700;letter-spacing:.12em;color:#5474a4;text-transform:uppercase}
    .intro{opacity:.78;font-size:17px;max-width:760px}.why{font-size:14px;line-height:1.6;border-radius:10px;padding:12px}
    .empty-state{padding:35px 25px;border:1px dashed #bdcce2;border-radius:15px;text-align:center;color:#526780}
    [data-testid="stAppViewContainer"]>.main .block-container{max-width:1250px;padding-top:3rem}
</style>''', unsafe_allow_html=True)
st.markdown('<div class="eyebrow">Мой киновечер · Практическая №5</div>', unsafe_allow_html=True)
st.title('MovieMatch')
st.markdown('<p class="intro">Подберите фильм под настроение и компанию. Анимация и аниме исключены. Все названия, рейтинги, постеры и описания приходят из TMDB API.</p>', unsafe_allow_html=True)

for name, default in [('movies', []), ('raw_data', {}), ('used_filters', None), ('favorites', {}), ('ai_filters', None)]:
    st.session_state.setdefault(name, default)


@st.cache_data(ttl=600, show_spinner=False)
def discover_cached(filters_json: str, page: int, _token: str, gateway: str):
    filters = Filters.validate(json.loads(filters_json))
    return TMDBClient(_token, gateway).discover(filters, page)


@st.cache_data(ttl=3600, show_spinner=False)
def details_cached(movie_id: int, _token: str, gateway: str):
    return TMDBClient(_token, gateway).details(movie_id)


def search(filters: Filters, surprise: bool = False):
    page = random.randint(1, 5) if surprise else 1
    filters_json = json.dumps(filters.to_dict(), sort_keys=True)
    data = discover_cached(filters_json, page, TOKEN, GATEWAY)
    if page != 1 and not data.get('results'):
        data = discover_cached(filters_json, 1, TOKEN, GATEWAY)
    candidates = rank_movies(data.get('results', []), replace(filters, count=9), seed=random.randrange(2**31) if surprise else 42)
    movies = []
    for movie in candidates:
        try:
            details = details_cached(movie['id'], TOKEN, GATEWAY)
            if any(g.get('id') == 16 for g in details.get('genres', [])):
                continue
            movie['runtime'] = details.get('runtime')
            movie['trailer_url'] = trailer_url(details)
        except MovieMatchError:
            continue
        # Проверяем длительность повторно по details: метаданные discover могут запаздывать.
        if not isinstance(movie['runtime'], (int, float)) or not 0 < movie['runtime'] <= filters.max_runtime:
            continue
        movies.append(movie)
        if len(movies) == filters.count:
            break
    st.session_state['movies'] = movies
    st.session_state['raw_data'] = data
    st.session_state['used_filters'] = filters.to_dict()


def cards(movies: list[dict], filters: Filters | None, favorites_view: bool = False, key_prefix: str = 'manual'):
    movies = [m for m in movies if 16 not in (m.get('genre_ids') or [])]
    if not movies:
        st.info('Пока пусто. Добавьте понравившийся фильм в избранное.' if favorites_view else 'Ничего не найдено. Снизьте минимальный рейтинг, расширьте годы или уберите часть фильтров.')
        return
    for start in range(0, len(movies), 3):
        for column, movie in zip(st.columns(3), movies[start:start+3]):
            with column, st.container(border=True):
                image = poster_url(movie.get('poster_path'))
                if image:
                    st.image(image, width='stretch')
                else:
                    st.caption('Постер не предоставлен TMDB')
                st.subheader(str(movie.get('title') or 'Без названия'))
                year = str(movie.get('release_date') or '—')[:4]
                runtime = f" · {movie['runtime']} мин" if movie.get('runtime') else ''
                st.markdown(f"**★ {movie.get('vote_average', 0):.1f}** · {year}{runtime}")
                st.caption(f"Голосов: {movie.get('vote_count', 0):,}".replace(',', ' '))
                st.write(movie.get('overview') or 'Описание пока отсутствует.')
                if filters:
                    # Текст составляется из проверенных полей API, без выдуманных фактов LLM.
                    st.info(explain(movie, filters))
                saved = movie['id'] in st.session_state['favorites']
                if st.button('Убрать из избранного' if saved else 'В избранное', key=f"favorite_{key_prefix}_{movie['id']}", width='stretch'):
                    if saved:
                        del st.session_state['favorites'][movie['id']]
                    else:
                        st.session_state['favorites'][movie['id']] = dict(movie)
                    st.rerun()
                st.link_button('Страница фильма в TMDB', f"https://www.themoviedb.org/movie/{movie['id']}", key=f"tmdb_{key_prefix}_{movie['id']}", width='stretch')
                if movie.get('trailer_url'):
                    st.link_button('Посмотреть трейлер', movie['trailer_url'], key=f"trailer_{key_prefix}_{movie['id']}", width='stretch')


manual_tab, phrase_tab, favorites_tab, ml_tab = st.tabs(['По фильтрам', 'Обычной фразой · AI', 'Избранное', 'Эксперимент ML'])

with manual_tab:
    with st.container(border=True):
        left, right = st.columns([1, 1])
        with left:
            mood = st.selectbox('Какое настроение?', list(MOODS), format_func=lambda key: MOODS[key][0])
            company = st.radio('С кем смотрим?', list(COMPANIES), format_func=COMPANIES.get, horizontal=True)
            genres = st.multiselect('Жанры — можно выбрать несколько', [g for g in GENRES if g != 16], format_func=GENRES.get)
            st.caption('Несколько жанров соединяются условием ИЛИ. Семейный режим подбирает игровые семейные фильмы.')
        with right:
            rating = st.slider('Минимальный рейтинг', 0.0, 9.5, 7.0, 0.1)
            years = st.slider('Годы выпуска', 1900, date.today().year, (2010, date.today().year))
            runtime = st.slider('Длительность не больше, минут', 30, 360, 180, 5)
        with st.expander('Дополнительные параметры'):
            language = st.selectbox('Язык оригинала', list(LANGUAGES), format_func=LANGUAGES.get)
            country = st.selectbox('Страна производства', list(COUNTRIES), format_func=COUNTRIES.get)
            count = st.select_slider('Сколько фильмов показать?', [3, 6, 9], value=6)
        filters = Filters.validate({'mood': mood, 'company': company, 'min_rating': rating, 'year_from': years[0], 'year_to': years[1], 'genres': genres, 'max_runtime': runtime, 'original_language': language, 'origin_country': country, 'count': count})
        first, second = st.columns([1, 1])
        search_pressed = first.button('Подобрать фильмы', type='primary', width='stretch')
        surprise_pressed = second.button('Удиви меня', width='stretch')
        if search_pressed or surprise_pressed:
            try:
                with st.spinner('Получаем фильмы из TMDB…'):
                    search(filters, surprise_pressed)
            except MovieMatchError as error:
                st.error(str(error))
    if st.session_state['used_filters']:
        used = Filters.validate(st.session_state['used_filters'])
        st.subheader('Подборка для вашего вечера')
        st.caption('Порядок учитывает рейтинг, число голосов и совпадение жанров. Новизна выдачи не является машинным обучением.')
        cards(st.session_state['movies'], used)
        with st.expander('Что отправлено в API и какой JSON получен'):
            st.code(API_URL := 'https://api.themoviedb.org/3/discover/movie')
            st.json(used.params())
            st.json(st.session_state['raw_data'])
    else:
        st.markdown('<div class="empty-state">Выберите параметры и нажмите «Подобрать фильмы». Здесь появятся настоящие рекомендации.</div>', unsafe_allow_html=True)

with phrase_tab:
    st.subheader('Расскажите, что хочется посмотреть')
    st.write('AI переводит фразу в фильтры. Названия, описания и рейтинги берутся только из TMDB.')
    phrase = st.text_area('Ваш запрос', 'Нас четверо, хочется чего-нибудь смешного, но не детского, после 2018 года, не дольше двух часов.', max_chars=800)
    if st.button('Подобрать по фразе', type='primary'):
        try:
            with st.spinner('Gemini разбирает пожелание…'):
                parsed = GeminiClient(AI_KEY, MODEL, GATEWAY).parse(phrase)
                st.session_state['ai_filters'] = parsed.to_dict()
            with st.spinner('TMDB подбирает реальные фильмы…'):
                search(parsed)
        except MovieMatchError as error:
            st.error(str(error))
    if st.session_state['ai_filters']:
        st.markdown('**Какие фильтры понял AI**')
        st.json(st.session_state['ai_filters'])
        if st.session_state['used_filters'] == st.session_state['ai_filters']:
            cards(st.session_state['movies'], Filters.validate(st.session_state['ai_filters']), key_prefix='ai')

with favorites_tab:
    st.subheader('Мои фильмы на потом')
    st.caption('Избранное хранится в текущей сессии. Его можно скачать и потом загрузить обратно.')
    st.download_button('Скачать избранное', json.dumps(list(st.session_state['favorites'].values()), ensure_ascii=False, indent=2), file_name='moviematch-favorites.json', mime='application/json')
    uploaded = st.file_uploader('Загрузить своё избранное JSON', type=['json'])
    if uploaded and st.button('Импортировать избранное'):
        try:
            if uploaded.size > 1_000_000:
                raise ValueError('Файл слишком большой.')
            values = json.load(uploaded)
            if not isinstance(values, list) or len(values) > 100:
                raise ValueError('Ожидается список не более 100 фильмов.')
            clean = {}
            for value in values:
                if not isinstance(value, dict) or not isinstance(value.get('id'), int) or value['id'] < 1 or not isinstance(value.get('title'), str):
                    raise ValueError('Некорректная запись фильма.')
                if not isinstance(value.get('genre_ids'), list) or 16 in value['genre_ids']:
                    continue
                # Не доверяем URL из загруженного файла.
                value = {key: value.get(key) for key in ['id', 'title', 'overview', 'vote_average', 'vote_count', 'release_date', 'poster_path', 'runtime', 'genre_ids']}
                if not isinstance(value.get('vote_average'), (int, float)):
                    value['vote_average'] = 0
                value['trailer_url'] = None
                clean[value['id']] = value
            st.session_state['favorites'] = clean
            st.success('Избранное загружено.')
        except (ValueError, TypeError):
            st.error('Этот файл не подходит для импорта избранного.')
    cards(list(st.session_state['favorites'].values()), None, True, key_prefix='saved')

with ml_tab:
    st.subheader('Бюджет фильма и сборы: простой ML-эксперимент')
    st.write('Отдельная линейная регрессия обучается на бюджетах и сборах реальных фильмов. Обычный подбор фильмов выше модель не обучает.')
    csv_path = ROOT / 'data' / 'regression_movies.csv'
    plot_path = ROOT / 'data' / 'regression_plot.png'
    metrics_path = ROOT / 'data' / 'regression_metrics.json'
    if csv_path.exists():
        import pandas as pd
        st.dataframe(pd.read_csv(csv_path), hide_index=True, width='stretch')
        if plot_path.exists():
            st.image(str(plot_path), width='stretch')
        if metrics_path.exists():
            metrics = json.loads(metrics_path.read_text(encoding='utf-8'))
            st.json(metrics)
        st.caption('MAE посчитана на отложенной части данных. Корреляция не означает причинность: один бюджет не объясняет успех фильма.')
    else:
        st.info('Для подготовки эксперимента запустите python regression_demo.py. Данные будут получены через TMDB API.')

st.divider()
st.caption('Бородин Артём Александрович, 25ИИ-Д-9-2. Выполнено с помощью Codex.')
st.subheader('Источники')
st.image('https://www.themoviedb.org/assets/v4/logos/v2/blue_short-8e7b30f73a4020692ccca9c88bafe5dcb6f8a62a4c6bc55cd9ba82bb2cd95f6c.svg', width=110)
st.caption('This product uses the TMDB API but is not endorsed or certified by TMDB.')

