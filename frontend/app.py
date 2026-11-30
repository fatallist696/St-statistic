"""Steam Analytics UI: saved favorites, active comparison and automatic history.

The frontend talks ONLY to FastAPI. PostgreSQL holds all saved collections.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed

import streamlit as st

from api_client import (
    ApiError,
    add_game,
    comparison_games,
    comparison_save,
    favorite_add,
    favorite_games,
    favorite_remove,
    list_games,
    refresh_game,
    search_steam,
    start_tracking,
    stop_tracking,
    tracked_games,
)
from reports import genres, online, overview, prices, reviews

st.set_page_config(page_title="Steam Analytics", page_icon="🎮", layout="wide")
st.title("🎮 Steam Analytics")
st.caption("Streamlit → FastAPI → PostgreSQL | Docker Compose")

with st.sidebar:
    st.header("Architecture")
    st.write("Frontend: Streamlit")
    st.write("Backend: FastAPI")
    st.write("Database: PostgreSQL")
    st.caption("API docs: http://localhost:8000/docs")

if "search_results" not in st.session_state:
    st.session_state.search_results = []
if "search_term" not in st.session_state:
    st.session_state.search_term = ""

try:
    games = list_games()
    favorites = favorite_games()
    comparison = comparison_games()
    tracking = tracked_games()
except ApiError as exc:
    st.error(f"Backend недоступен: {exc}")
    st.info("Проверьте Docker Compose и http://localhost:8000/health")
    st.stop()

options = {int(g["app_id"]): f"{g['name']} ({g['app_id']})" for g in games}
fav_ids = [int(g["app_id"]) for g in favorites if int(g["app_id"]) in options]
saved_comparison = [int(g["app_id"]) for g in comparison if int(g["app_id"]) in options]
tracked_ids = {int(g["app_id"]) for g in tracking}
selected_ids = list(saved_comparison)

# PostgreSQL is the source of truth; restore comparison after browser refresh,
# manual changes in favorites, and changes made via Swagger/API.
st.session_state.compare_selection = saved_comparison


def save_compare_and_reload(ids: list[int], success_message: str):
    """Persist selected comparison games; do not change user history."""
    try:
        comparison_save(ids)
    except ApiError as exc:
        st.error(f"Не удалось сохранить сравнение: {exc}")
    else:
        st.toast(success_message, icon="✅")
        st.rerun()


def tracking_action(app_ids: list[int], enable: bool):
    """Collector selection is independent of comparison and favorites."""
    try:
        if enable:
            start_tracking(app_ids)
        else:
            stop_tracking(app_ids)
    except ApiError as exc:
        st.error(f"Не удалось изменить автосбор: {exc}")
    else:
        st.rerun()


def update_online_for_games(app_ids: list[int]):
    """Update online instantly without changing persistent tracking settings."""
    if not app_ids:
        st.warning("Сначала добавьте игры")
        return
    completed = ok = 0
    progress = st.progress(0, text=f"0 / {len(app_ids)}")
    with ThreadPoolExecutor(max_workers=min(3, len(app_ids))) as executor:
        tasks = {executor.submit(refresh_game, app_id, "online"): app_id for app_id in app_ids}
        for future in as_completed(tasks):
            app_id = tasks[future]
            completed += 1
            try:
                future.result()
                ok += 1
            except Exception as exc:
                st.warning(f"{options.get(app_id, app_id)}: {exc}")
            progress.progress(completed / len(app_ids), text=f"{completed} / {len(app_ids)}")
    if ok:
        st.success(f"Онлайн обновлён: {ok} из {len(app_ids)}. История сохранена.")


def add_and_select(app_id: int):
    """New Steam game goes straight to favorites and, if possible, comparison."""
    try:
        with st.spinner("Добавляем игру в каталог Steam Analytics..."):
            added = add_game(app_id)
            favorite_add([app_id])
            current = [int(g["app_id"]) for g in comparison_games()]
            if app_id not in current and len(current) < 10:
                comparison_save(current + [app_id])
    except ApiError as exc:
        st.error(str(exc))
        return
    st.toast(f"Добавлена: {added['name']}", icon="✅")
    st.rerun()


st.subheader("🎮 Мои игры и сравнение")
tab_library, tab_compare = st.tabs(["⭐ Мои игры", "⚖️ Сравниваем сейчас"])

with tab_library:
    st.caption("Избранное, сравнение и автосбор хранятся в PostgreSQL. Удаление из избранного НЕ удаляет историю.")
    metric_favs, metric_compare, metric_track = st.columns(3)
    metric_favs.metric("В избранном", len(fav_ids))
    metric_compare.metric("В сравнении", len(selected_ids))
    metric_track.metric("Автосбор включён", len(tracked_ids))

    if fav_ids:
        st.markdown("#### Быстрые действия с избранным")
        bulk1, bulk2, bulk3 = st.columns(3)
        if bulk1.button("➕ Все избранные в сравнение", use_container_width=True,
                        help="Добавляет до 10 игр, не убирая уже выбранные"):
            updated = selected_ids + [app_id for app_id in fav_ids if app_id not in selected_ids]
            if len(updated) > 10:
                st.warning("В сравнении максимум 10 игр. Уберите лишние или добавьте игры по одной.")
            else:
                save_compare_and_reload(updated, "Избранные игры добавлены в сравнение")
        if bulk2.button("🔄 Обновить онлайн избранного", use_container_width=True,
                        help="Разовый сбор текущего онлайна, без изменения автосбора"):
            update_online_for_games(fav_ids)
        not_tracked = [app_id for app_id in fav_ids if app_id not in tracked_ids]
        if bulk3.button("⏱ Включить автосбор избранного", use_container_width=True,
                        disabled=not not_tracked, help="Новые замеры каждые 5 минут"):
            tracking_action(not_tracked, enable=True)

        st.markdown("#### Сохранённые игры")
        for game in favorites:
            app_id = int(game["app_id"])
            is_compared = app_id in selected_ids
            is_tracked = app_id in tracked_ids
            with st.container(border=True):
                info, compare_col, online_col, track_col, remove_col = st.columns([4.3, 2, 1.7, 2.2, 1.2])
                info.markdown(f"**⭐ {game['name']}**")
                info.caption(f"AppID {app_id} · {'⏱ Автосбор активен' if is_tracked else 'Автосбор выключен'}")

                compare_label = "➖ Из сравнения" if is_compared else "➕ В сравнение"
                if compare_col.button(compare_label, key=f"compare_fav_{app_id}", use_container_width=True,
                                      disabled=not is_compared and len(selected_ids) >= 10):
                    new_ids = [i for i in selected_ids if i != app_id] if is_compared else selected_ids + [app_id]
                    save_compare_and_reload(new_ids, "Список сравнения обновлён")

                if online_col.button("🔄 Онлайн", key=f"online_fav_{app_id}", use_container_width=True,
                                     help="Получить свежие данные и сохранить очередной замер"):
                    update_online_for_games([app_id])

                track_label = "⏸ Остановить" if is_tracked else "⏱ Автосбор 5 мин"
                if track_col.button(track_label, key=f"track_fav_{app_id}", use_container_width=True):
                    tracking_action([app_id], enable=not is_tracked)

                if remove_col.button("Удалить ⭐", key=f"remove_fav_{app_id}", use_container_width=True,
                                     help="Только убрать из избранного: история и сравнение останутся"):
                    try:
                        favorite_remove([app_id])
                        st.rerun()
                    except ApiError as exc:
                        st.error(str(exc))
    else:
        st.info("Список избранного пуст. Добавьте игру из уже сохранённого каталога ниже.")

    with st.expander("➕ Добавить игру из существующего каталога", expanded=not bool(fav_ids)):
        st.caption("Игра уже хранится в базе: Steam API заново вызывать не нужно.")
        query = st.text_input("Поиск по каталогу", key="favorites_catalog_search", placeholder="Например: Warhammer")
        if len(query.strip()) >= 2:
            matches = [app_id for app_id, title in options.items()
                       if query.strip().lower() in title.lower() and app_id not in fav_ids][:100]
            if matches:
                picked = st.selectbox("Найденные игры", matches,
                                      format_func=lambda i: options[i], key="favorite_catalog_pick")
                if st.button("⭐ В избранное", key="favorite_catalog_add"):
                    try:
                        favorite_add([picked])
                        st.rerun()
                    except ApiError as exc:
                        st.error(str(exc))
            else:
                st.info("Новых совпадений нет. Попробуйте поиск Steam или AppID.")
        else:
            st.caption("Введите минимум 2 символа.")

    with st.expander("🔎 Найти новую игру в Steam / добавить по AppID"):
        mode = st.radio("Метод поиска", ["По названию", "По AppID"], horizontal=True)
        if mode == "По названию":
            term = st.text_input("Название игры", placeholder="Например: Cyberpunk 2077")
            if st.button("Искать в Steam"):
                if len(term.strip()) < 2:
                    st.warning("Введите минимум 2 символа")
                else:
                    try:
                        with st.spinner("Поиск..."):
                            st.session_state.search_results = search_steam(term.strip())
                            st.session_state.search_term = term.strip()
                    except ApiError as exc:
                        st.error(str(exc))
            results = st.session_state.search_results
            if results:
                found = {f"{item['name']} ({item['id']})": int(item["id"])
                         for item in results if item.get("name") and item.get("id")}
                if found:
                    chosen = st.selectbox("Выберите игру", list(found))
                    if st.button("➕ Добавить игру"):
                        add_and_select(found[chosen])
            elif st.session_state.search_term:
                st.info("Ничего не найдено. Попробуйте другое название или AppID.")
        else:
            new_app_id = st.number_input("Steam AppID", min_value=1, step=1, value=1091500)
            if st.button("➕ Добавить по AppID"):
                add_and_select(int(new_app_id))

with tab_compare:
    st.caption("Здесь только игры для графиков (максимум 10). Можно добавить их одной кнопкой прямо из избранного.")

    def save_selection_callback():
        try:
            comparison_save(list(st.session_state.compare_selection))
        except ApiError as exc:
            st.session_state.compare_save_error = str(exc)

    st.multiselect(
        "Игры для сравнения",
        options=list(options),
        format_func=lambda app_id: ("⭐ " if app_id in fav_ids else "") + options[app_id],
        max_selections=10,
        key="compare_selection",
        on_change=save_selection_callback,
    )
    if st.session_state.pop("compare_save_error", None):
        st.error("Не удалось сохранить выбор. Обновите страницу, чтобы восстановить список из базы.")
    st.caption("Изменения автоматически сохраняются в PostgreSQL.")
    ca, cb = st.columns(2)
    if ca.button("⭐ Добавить сравниваемые в избранное", disabled=not selected_ids, use_container_width=True):
        try:
            favorite_add(selected_ids)
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))
    if cb.button("Очистить сравнение", disabled=not selected_ids, use_container_width=True):
        save_compare_and_reload([], "Список сравнения очищен")

st.divider()
st.subheader("Data collection")
with st.expander("Update selected games", expanded=True):
    c1, c2, c3, c4 = st.columns(4)
    pressed = {
        "details": c1.button("Update details", use_container_width=True),
        "online": c2.button("Update online", use_container_width=True),
        "reviews": c3.button("Update reviews", use_container_width=True),
        "prices": c4.button("Update prices", use_container_width=True),
    }
    update_all = st.button("🔄 Update everything", type="primary", use_container_width=True)
    speed = st.selectbox(
        "Update speed",
        ["Balanced (2 games)", "Fast (3 games)", "Careful (1 game)"],
        help="Updates different games concurrently. Each game's operations run in order. "
             "Steam may limit requests, especially at high speed.",
    )


def update_one_game(game_id: int, kinds_to_update: list[str]):
    """Worker thread: only HTTP requests; never call Streamlit from a worker."""
    results = []
    for kind in kinds_to_update:
        try:
            results.append((kind, refresh_game(game_id, kind), None))
        except ApiError as exc:
            results.append((kind, None, exc))
            if exc.status_code == 429:
                break  # Avoid more calls for this game when Steam is rate limiting.
    return game_id, results


kinds = list(pressed) if update_all else [kind for kind, active in pressed.items() if active]
if kinds:
    if not selected_ids:
        st.warning("Select at least one game")
    else:
        worker_count = {
            "Balanced (2 games)": 2,
            "Fast (3 games)": 3,
            "Careful (1 game)": 1,
        }[speed]
        total = len(selected_ids) * len(kinds)
        progress = st.progress(0, text=f"0 / {total} operations completed")
        successful = failed = processed = 0
        rate_limited = False
        # A single game is updated sequentially to avoid conflicting writes.
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futures = {pool.submit(update_one_game, game_id, kinds): game_id
                       for game_id in selected_ids}
            for future in as_completed(futures):
                game_id = futures[future]
                try:
                    _, results = future.result()
                except Exception as exc:
                    failed += len(kinds)
                    processed += len(kinds)
                    st.warning(f"{game_id}: unexpected error: {exc}")
                else:
                    for kind, result, error in results:
                        processed += 1
                        if error is None:
                            successful += 1
                            st.write(f"✅ {game_id}: {kind} — {result}")
                        else:
                            failed += 1
                            st.warning(f"{game_id}: {kind}: {error}")
                            if error.status_code == 429:
                                rate_limited = True
                progress.progress(min(processed / total, 1.0),
                                  text=f"{processed} / {total} operations completed")
        if rate_limited:
            st.error("Steam rate limit reached. Wait before trying again; use Careful mode.")
        st.success(f"Finished: {successful} successful, {failed} failed")


st.subheader("⏱️ Automatic online history")
with st.expander("Every 5 minutes — track games in the background", expanded=True):
    st.caption("The separate collector container saves a new player-count snapshot every 5 minutes, even if this page is closed. Only games you enable are tracked. No historical records are deleted by stopping tracking.")
    try:
        saved_tracking = tracked_games()
        enabled_ids = {int(game["app_id"]) for game in saved_tracking}
        st.write(f"Currently tracking **{len(enabled_ids)}** game(s)")
        if saved_tracking:
            st.caption("Tracking: " + ", ".join(f"{game['name']} ({game['app_id']})" for game in saved_tracking))
        left, right = st.columns(2)
        if left.button("▶ Start tracking selected", use_container_width=True, disabled=not selected_ids):
            start_tracking(selected_ids)
            st.success("Tracking enabled. First snapshot will be collected on the next collector cycle (within about 5 minutes).")
            st.rerun()
        selected_tracked = sorted(enabled_ids.intersection(selected_ids))
        if right.button("■ Stop tracking selected", use_container_width=True, disabled=not selected_tracked):
            stop_tracking(selected_tracked)
            st.success("Tracking disabled. Saved history is preserved.")
            st.rerun()
    except ApiError as exc:
        st.error(f"Tracking settings unavailable: {exc}")


st.divider()
tab_overview, tab_online, tab_reviews, tab_genres, tab_prices = st.tabs(
    ["Overview", "Online", "Reviews", "Genres & Platforms", "Prices"]
)

# Each page is responsible only for presentation and charting.
for tab, render in (
    (tab_overview, overview.render),
    (tab_online, online.render),
    (tab_reviews, reviews.render),
    (tab_genres, genres.render),
    (tab_prices, prices.render),
):
    with tab:
        try:
            render(selected_ids)
        except ApiError as exc:
            st.error(f"Unable to load this report: {exc}")

st.divider()
st.caption("Steam Analytics Platform | FastAPI + PostgreSQL + Docker + Streamlit")
