
import streamlit as st
import pandas as pd
import pymysql


def get_connection():
    connection = pymysql.connect(
        host="localhost",
        port=3306,
        user="root",
        password="your_password",  # 公開用に変更。本人の環境では実際のパスワードを使う
        database="sales_analysis",
        charset="utf8mb4"
    )

    return connection


# ここから下は、全部データベースへの問い合わせ。グラフや表ひとつにつき、検索がだいたいひとつ対応している。
# 検索のたびに「接続 → DataFrameにする → 閉じる」を繰り返す。開きっぱなしにすると接続がたまるので。
#集計は全部、完了した注文（completed）だけで計算している。キャンセルや返金を売上に入れないため。例外は注文ステータス別の件数だけで、あれは全部の注文を数えている。

# グラフ1：日別の売上
def get_daily_sales():
    query = """
        SELECT
            DATE(o.order_date) AS sales_date,
            COUNT(DISTINCT o.order_id) AS order_count,
            SUM(oi.quantity * oi.unit_price) AS total_sales
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.order_status = 'completed'
        GROUP BY DATE(o.order_date)
        ORDER BY sales_date;
    """

    connection = get_connection()

    df = pd.read_sql(query, connection)
    connection.close()
    return df


# グラフ2：プラットフォーム別の売上（プラットフォーム名、注文件数、売上高）
def get_platform_sales():
    query = """
        SELECT
            o.platform,
            COUNT(DISTINCT o.order_id) AS order_count,
            SUM(oi.quantity * oi.unit_price) AS total_sales
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.order_status = 'completed'
        GROUP BY o.platform
        ORDER BY total_sales DESC;
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# グラフ3：商品別の売上。LIMIT 10 で上位10件だけ取る。24商品全部出すと表が混むので。
def get_product_performance():
    query = """
        SELECT
            p.product_name,
            SUM(oi.quantity) AS total_quantity,
            SUM(oi.quantity * oi.unit_price) AS total_sales,
            SUM(oi.quantity * (oi.unit_price - p.purchase_cost)) AS gross_profit
        FROM order_items oi
        JOIN orders o
            ON oi.order_id = o.order_id
        JOIN products p
            ON oi.product_id = p.product_id
        WHERE o.order_status = 'completed'
        GROUP BY p.product_id, p.product_name
        ORDER BY total_sales DESC
        LIMIT 10;
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# Overview 用に上位5件だけ取る関数。詳細ページの Top 10 とは分けたくて、元の関数はそのままにして、こちらを別に作った。
def get_product_top5():
    query = """
        SELECT
            p.product_name,
            SUM(oi.quantity) AS total_quantity,
            SUM(oi.quantity * oi.unit_price) AS total_sales,
            SUM(oi.quantity * (oi.unit_price - p.purchase_cost)) AS gross_profit
        FROM order_items oi
        JOIN orders o
            ON oi.order_id = o.order_id
        JOIN products p
            ON oi.product_id = p.product_id
        WHERE o.order_status = 'completed'
        GROUP BY p.product_id, p.product_name
        ORDER BY total_sales DESC
        LIMIT 5;
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# KPI の最初の3つ用。結果は1行だけ返ってくる。
def get_sales_summary():
    query = """
        SELECT
            COUNT(*) AS completed_orders,
            SUM(order_sales) AS total_sales,
            AVG(order_sales) AS average_order_value
        FROM (
            SELECT
                o.order_id,
                SUM(oi.quantity * oi.unit_price) AS order_sales
            FROM orders o
            JOIN order_items oi
                ON o.order_id = oi.order_id
            WHERE o.order_status = 'completed'
            GROUP BY o.order_id
        ) AS order_summary;
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# KPI の4つ目、粗利率用。
def get_profit_margin():
    query = """
        SELECT
            ROUND(
                SUM(oi.quantity * (oi.unit_price - p.purchase_cost))
                / SUM(oi.quantity * oi.unit_price) * 100,
                2
            ) AS gross_profit_margin
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        JOIN products p
            ON oi.product_id = p.product_id
        WHERE o.order_status = 'completed';
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# 週ごとの売上。
# WEEKDAY() は「月曜から何日過ぎたか」を返す（木曜なら3）。注文日からその分を引くと、その週の月曜になる。
# 例えば 2026-11-26（木）なら 26-3 で 11-23（月）。その月曜を週の目印にしてグループ化している。
def get_weekly_sales():
    query = """
        SELECT
            DATE_SUB(
                DATE(o.order_date),
                INTERVAL WEEKDAY(o.order_date) DAY
            ) AS sales_week,
            COUNT(DISTINCT o.order_id) AS order_count,
            SUM(oi.quantity * oi.unit_price) AS total_sales
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.order_status = 'completed'
        GROUP BY sales_week
        ORDER BY sales_week;
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# プラットフォーム × カテゴリーのクロス集計。
def get_platform_category():
    query = """
        SELECT
            o.platform,
            p.category,
            SUM(oi.quantity) AS total_quantity,
            SUM(oi.quantity * oi.unit_price) AS total_sales
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        JOIN products p
            ON oi.product_id = p.product_id
        WHERE o.order_status = 'completed'
        GROUP BY o.platform, p.category
        ORDER BY o.platform, total_sales DESC;
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# 注文ステータス別の件数。これは completed で絞らないで、全部の注文を数える。
def get_order_status():
    query = """
        SELECT
            order_status,
            COUNT(*) AS order_count
        FROM orders
        GROUP BY order_status;
    """

    connection = get_connection()
    df = pd.read_sql(query, connection)
    connection.close()
    return df


# カテゴリーはデータベースに英語で入っているので、表示するときに日本語へ変えるための表。
# 私のデータにあるカテゴリーはこの5つだけ。
CATEGORY_NAME_JP = {
    "Electronics": "電子機器",
    "Lifestyle": "ライフスタイル",
    "Home": "ホーム",
    "Stationery": "文房具",
    "Office": "オフィス用品"
}


# 注文ステータスも同じく、英語から日本語への表。データにあるのはこの4つだけ。
STATUS_NAME_JP = {
    "completed": "完了",
    "processing": "処理中",
    "cancelled": "キャンセル",
    "refunded": "返金済み"
}


# 注文明細の検索。プラットフォーム、ステータス、日付で絞り込みができる。
def get_order_details(platform, status, date_range):
    query = """
        SELECT
            o.platform_order_id,
            o.order_date,
            o.platform,
            o.order_status,
            p.product_name,
            p.category,
            oi.quantity,
            oi.unit_price,
            oi.quantity * oi.unit_price AS total_sales
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        JOIN products p
            ON oi.product_id = p.product_id

        WHERE 1=1
    """

    params = []

    if platform != "All":
        query += " AND o.platform = %s"
        params.append(platform)

    if status != "All":
        query += " AND o.order_status = %s"
        params.append(status)


    # 日付は、開始日だけ選んだ状態で検索すると、すぐにエラーになるので、開始と終了の2つが揃ってから始まる。
    if date_range and len(date_range) == 2:
        query += " AND DATE(o.order_date) BETWEEN %s AND %s"
        params.extend([date_range[0], date_range[1]])

    # WHERE 1=1 は、条件を後から足しやすくするための書き方。1=1 は常に正しいので、その後ろに AND でつなげていける。
    query += " ORDER BY o.order_date DESC"

    connection = get_connection()
    df = pd.read_sql(query, connection, params=params)
    connection.close()
    return df


st.set_page_config(
    page_title="売上分析ダッシュボード",
    page_icon="📊",
    layout="wide"
)

st.title("売上分析ダッシュボード")

st.caption("複数の販売チャネルにおける売上状況の概要")

st.sidebar.title("メニュー")
st.sidebar.caption("Sales Analytics")

# サイドバーのページ選択。中身は英語のまま持っておいて、表示だけ日本語にしている。
page = st.sidebar.radio(
    "ページ選択",
    ["Overview", "Sales", "Products", "Orders"],
    format_func=lambda x: {
        "Overview": "概要",
        "Sales": "売上分析",
        "Products": "商品分析",
        "Orders": "注文分析"
    }[x]
)


if page == "Overview":
    st.header("概要")


    sales_summary = get_sales_summary()
    profit_margin = get_profit_margin()
    # KPI の数字を、検索結果の1行目から取り出す。
    total_sales = sales_summary.loc[0, "total_sales"]
    completed_orders = sales_summary.loc[0, "completed_orders"]
    average_order_value = sales_summary.loc[0, "average_order_value"]
    gross_profit_margin = profit_margin.loc[0, "gross_profit_margin"]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        with st.container(border=True):
            st.metric("総売上高", f"¥{total_sales:,.0f}")
    with col2:
        with st.container(border=True):
            st.metric("完了注文数", f"{completed_orders:,.0f}")
    with col3:
        with st.container(border=True):
            st.metric("平均注文単価", f"¥{average_order_value:,.0f}")
    with col4:
        with st.container(border=True):
            st.metric("売上総利益率", f"{gross_profit_margin:.2f}%")

    st.divider()

    with st.container(border=True):
        # 週別売上推移。日付のままで棒グラフにすると棒が細くなりすぎたので、第1週、第2週…という文字のラベルに変えてから描く。
        # st.bar_chart は列名がそのまま軸の名前になるので、total_sales は売上高に変えておく。
        st.subheader("週別売上推移")
        weekly_sales = get_weekly_sales()
        weekly_sales["週"] = [f"第{i + 1}週" for i in range(len(weekly_sales))]
        weekly_chart = weekly_sales.rename(columns={"total_sales": "売上高"})
        st.bar_chart(
            weekly_chart,
            x="週",
            y="売上高",
            color="#8B7CF0"
        )

    middle_col1, middle_col2 = st.columns(2)

    with middle_col1:
        with st.container(border=True, height=400):
            # 左右のカードは height を同じ数字にして、高さがそろうようにした。
            st.subheader("販売チャネル別売上高")

            platform_sales = get_platform_sales()
            st.table(
                platform_sales.rename(columns={
                    "platform": "販売チャネル",
                    "order_count": "注文数",
                    "total_sales": "売上高"
                }).set_index("販売チャネル")
            )

    with middle_col2:
        with st.container(border=True, height=400):
            # 注文状況。st.progress は 0 から 1 の割合を入れるものなので、バーの長さは「そのステータスの件数 ÷ 全体の件数」で決める。
            st.subheader("注文状況")
            order_status = get_order_status()
            total_orders = order_status["order_count"].sum()
            status_name_jp = {
                "completed": "完了",
                "processing": "処理中",
                "cancelled": "キャンセル",
                "refunded": "返金済み"
            }
            for _, row in order_status.iterrows():
                status_jp = status_name_jp[row["order_status"]]
                st.write(f"{status_jp}　{row['order_count']:,.0f}")
                st.progress(row["order_count"] / total_orders)

    product_performance = get_product_top5()

    bottom_col1, bottom_col2 = st.columns(2)

    with bottom_col1:
        with st.container(border=True, height=560):
            # Top 3 は写真つき。写真は順位ではなく商品名に結びつける。順位に結びつけると、ランキングが変わったときに写真がずれてしまうので。
            st.subheader("人気商品ランキング Top 3")
            top3_products = product_performance.head(3)
            product_images = {
                "Wireless Mouse": "assets/mouse.jpg",
                "Mechanical Keyboard": "assets/keyboard.jpg",
                "Waterproof Backpack": "assets/Waterproof Backpack.jpg",
                "Bluetooth Earbuds": "assets/headphone.jpg",
                "USB Flash Drive 64GB": "assets/usb_flash_drive.jpg",
                "Notebook Set": "assets/notebook_set.jpg"
            }
            top3_col1, top3_col2, top3_col3 = st.columns(3)
            top3_columns = [top3_col1, top3_col2, top3_col3]
            for i in range(3):
                row = top3_products.iloc[i]
                with top3_columns[i]:
                    st.write(f"**{i + 1}位**")
                    if row["product_name"] in product_images:
                        st.image(product_images[row["product_name"]], use_container_width=True)
                    else:
                        st.caption("画像がありません")
                    st.write(row["product_name"])
                    st.write(f"¥{row['total_sales']:,.0f}")

    with bottom_col2:
        with st.container(border=True, height=560):
            # Top 5。横向きの棒グラフだと商品名が縦書きになって読めなかったので、名前＋金額＋progress の形にした。
            st.subheader("人気商品ランキング Top 5")

            max_sales = product_performance["total_sales"].max()
            for _, row in product_performance.iterrows():
                st.write(f"{row['product_name']}　¥{row['total_sales']:,.0f}")
                st.progress(row["total_sales"] / max_sales)


elif page == "Sales":
    st.header("売上分析")

    # 日別の売上推移。軸の名前を日本語にするために、列名を変えてから描く。色は Overview と同じ紫にそろえた。
    st.subheader("日別売上推移")
    daily_sales = get_daily_sales()
    daily_chart = daily_sales.rename(columns={
        "sales_date": "日付",
        "total_sales": "売上高"
    })
    st.line_chart(
        daily_chart,
        x="日付",
        y="売上高",
        color="#8B7CF0"
    )

    st.divider()


    # カテゴリーは表示の前に日本語に変える。
    st.subheader("販売チャネル別カテゴリー分析")
    st.caption("販売チャネル・商品カテゴリー別の売上実績")

    platform_category = get_platform_category()

    platform_category["category"] = platform_category["category"].map(CATEGORY_NAME_JP)

    st.dataframe(
        platform_category.rename(columns={
            "platform": "販売チャネル",
            "category": "商品カテゴリー",
            "total_quantity": "販売数量",
            "total_sales": "売上高"
        }),
        use_container_width=True,
        hide_index=True
    )


elif page == "Products":
    st.header("商品分析")

    st.subheader("商品別売上ランキング")
    st.caption("売上高上位10商品")

    product_performance = get_product_performance()

    st.dataframe(
        product_performance.rename(columns={
            "product_name": "商品名",
            "total_quantity": "販売数量",
            "total_sales": "売上高",
            "gross_profit": "売上総利益"
        }),
        use_container_width=True,
        hide_index=True
    )
    st.divider()

    # 粗利益。商品名が長くて棒グラフだと読みにくかったので、Top 5 と同じ progress の形にした。
    st.subheader("商品別売上総利益")

    max_profit = product_performance["gross_profit"].max()
    for _, row in product_performance.iterrows():
        st.write(f"{row['product_name']}　¥{row['gross_profit']:,.0f}")
        st.progress(row["gross_profit"] / max_profit)


elif page == "Orders":
    st.header("注文分析")


    st.divider()

    platform = st.selectbox(
        "販売チャネル",
        ["All", "Amazon", "Rakuten", "Website"],
        format_func=lambda x: {
            "All": "すべて",
            "Amazon": "Amazon",
            "Rakuten": "楽天市場",
            "Website": "自社サイト"
        }[x]
    )
    status = st.selectbox(
        "注文ステータス",
        ["All", "completed", "processing", "cancelled", "refunded"],
        format_func=lambda x: {
            "All": "すべて",
            "completed": "完了",
            "processing": "処理中",
            "cancelled": "キャンセル",
            "refunded": "返金済み"
        }[x]
    )
    date_range = st.date_input(
        "注文日",
        []
    )

    # ここで選んだ条件を、そのまま検索関数に渡す。
    order_details = get_order_details(
        platform,
        status,
        date_range
    )

    order_details["category"] = order_details["category"].map(CATEGORY_NAME_JP)

    order_details["order_status"] = order_details["order_status"].map(STATUS_NAME_JP)

    # 明細を表示する前に、カテゴリーとステータスを日本語に変えておく。
    st.subheader("注文明細")
    st.caption("選択した条件に基づく注文詳細")
    st.dataframe(
        order_details.rename(columns={
            "platform_order_id": "プラットフォーム注文番号",
            "order_date": "注文日",
            "platform": "販売チャネル",
            "order_status": "注文ステータス",
            "product_name": "商品名",
            "category": "商品カテゴリー",
            "quantity": "数量",
            "unit_price": "販売単価",
            "total_sales": "売上高"
        }),
        use_container_width=True,
        hide_index=True
    )
