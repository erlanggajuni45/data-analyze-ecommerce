import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
import streamlit as st

# Set Konfigurasi Halaman Streamlit
st.set_page_config(
    page_title="E-Commerce Performance & Customer Dashboard",
    page_icon="🛒",
    layout="wide"
)

# Set style visualisasi
sns.set_theme(style="whitegrid")

# Helper Functions untuk Pemrosesan Data
def create_daily_orders_df(df):
    daily_orders_df = df.resample(rule='D', on='order_purchase_timestamp').agg({
        "order_id": "nunique",
        "price": "sum"
    }).reset_index()
    daily_orders_df.rename(columns={
        "order_id": "order_count",
        "price": "revenue"
    }, inplace=True)
    return daily_orders_df

def create_sum_category_revenue_df(df):
    category_revenue_df = df.groupby("product_category_name").price.sum().sort_values(ascending=False).reset_index()
    category_revenue_df.rename(columns={"price": "total_revenue"}, inplace=True)
    return category_revenue_df

def create_bystate_df(df):
    bystate_df = df.groupby(by="customer_state").agg({
        "price": "sum",
        "customer_unique_id": "nunique"
    }).reset_index()
    bystate_df.rename(columns={
        "price": "total_revenue",
        "customer_unique_id": "customer_count"
    }, inplace=True)
    bystate_df.sort_values(by="total_revenue", ascending=False, inplace=True)
    return bystate_df

def create_rfm_df(df):
    rfm_df = df.groupby(by="customer_unique_id", as_index=False).agg({
        "order_purchase_timestamp": "max",
        "order_id": "count",
        "price": "sum"
    })
    rfm_df.columns = ["customer_id", "max_order_timestamp", "frequency", "monetary"]
    
    recent_date = df["order_purchase_timestamp"].max()
    rfm_df["recency"] = rfm_df["max_order_timestamp"].apply(lambda x: (recent_date - x).days)
    rfm_df.drop("max_order_timestamp", axis=1, inplace=True)
    rfm_df['short_customer_id'] = rfm_df['customer_id'].str[:8]
    return rfm_df

# 1. Load Data Utama
@st.cache_data
def load_data():
    df = pd.read_csv("dashboard/main_data.csv")
    df["order_purchase_timestamp"] = pd.to_datetime(df["order_purchase_timestamp"])
    return df

main_df = load_data()

# 2. Sidebar Filter Tanggal
min_date = main_df["order_purchase_timestamp"].min().date()
max_date = main_df["order_purchase_timestamp"].max().date()

with st.sidebar:
    
    st.title("E-Commerce Dashboard")
    
    # Filter Date
    dates = st.date_input(
        label='Rentang Waktu Analisis',
        min_value=min_date,
        max_value=max_date,
        value=[min_date, max_date]
    )
    
    start_date = dates[0]
    
    if len(dates) == 2:
        end_date = dates[1]

# Filter dataframe berdasarkan tanggal yang dipilih
if len(dates) == 2:
    filtered_df = main_df[
        (main_df["order_purchase_timestamp"].dt.date >= start_date) & 
        (main_df["order_purchase_timestamp"].dt.date <= end_date)
    ]
else:
    filtered_df = main_df[
        (main_df["order_purchase_timestamp"].dt.date >= start_date)
    ]   

# Menyiapkan dataframe agregasi
daily_orders_df = create_daily_orders_df(filtered_df)
category_revenue_df = create_sum_category_revenue_df(filtered_df)
bystate_df = create_bystate_df(filtered_df)
rfm_df = create_rfm_df(filtered_df)

# Header Utama
st.header("📊 E-Commerce Performance & Customer Dashboard")
st.markdown("Dashboard ini menyajikan analisis performa penjualan, sebaran wilayah pelanggan, dan segmentasi RFM berdasarkan E-Commerce Public Dataset.")

# 3. Metrik Utama (KPIs)
col1, col2, col3 = st.columns(3)
with col1:
    total_orders = filtered_df["order_id"].nunique()
    st.metric("Total Transaksi", value=f"{total_orders:,}")

with col2:
    total_revenue = filtered_df["price"].sum()
    st.metric("Total Revenue", value=f"R$ {total_revenue:,.2f}")

with col3:
    total_customers = filtered_df["customer_unique_id"].nunique()
    st.metric("Total Pelanggan Unik", value=f"{total_customers:,}")

st.divider()

# 4. Visualisasi Pertanyaan 1: Performa Kategori Produk (Revenue Terbesar & Terendah)
st.subheader("🛍️ Best & Worst Performing Product Categories by Revenue")

fig, ax = plt.subplots(nrows=1, ncols=2, figsize=(18, 6))

colors_top = ["#7209B7", "#D3D3D3", "#D3D3D3", "#D3D3D3", "#D3D3D3"]
colors_bottom = ["#F72585", "#D3D3D3", "#D3D3D3", "#D3D3D3", "#D3D3D3"]

# Top 5
sns.barplot(
    x="total_revenue", y="product_category_name", 
    data=category_revenue_df.head(5), 
    palette=colors_top, hue="product_category_name", legend=False, ax=ax[0]
)
ax[0].set_ylabel(None)
ax[0].set_xlabel("Total Revenue (BRL)", fontsize=11)
ax[0].set_title("Top 5 Categories", loc="center", fontsize=14)
ax[0].tick_params(axis='y', labelsize=11)
ax[0].xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f'{x*1e-6:.1f}M' if x >= 1e6 else f'{x*1e-3:.0f}K'))

# Bottom 5
bottom_5_df = category_revenue_df.sort_values(by='total_revenue', ascending=True).head(5)
sns.barplot(
    x="total_revenue", y="product_category_name", 
    data=bottom_5_df, 
    palette=colors_bottom, hue="product_category_name", legend=False, ax=ax[1]
)
ax[1].set_ylabel(None)
ax[1].set_xlabel("Total Revenue (BRL)", fontsize=11)
ax[1].set_title("Bottom 5 Categories", loc="center", fontsize=14)
ax[1].tick_params(axis='y', labelsize=11)
ax[1].invert_xaxis()
ax[1].yaxis.set_label_position("right")
ax[1].yaxis.tick_right()
ax[1].xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f'{x:.0f}'))

st.pyplot(fig)

st.divider()

# 5. Visualisasi Pertanyaan 2: Distribusi Geografis Pendapatan per State
st.subheader("📍 Revenue Distribution by Customer State")

fig, ax = plt.subplots(figsize=(14, 6))
colors_state = ["#7209B7" if state == bystate_df['customer_state'].iloc[0] else "#D3D3D3" for state in bystate_df['customer_state']]

sns.barplot(
    x="customer_state", y="total_revenue", 
    data=bystate_df, palette=colors_state, hue="customer_state", legend=False, ax=ax
)
ax.set_title("Total Revenue by State in Brazil", fontsize=14, pad=15)
ax.set_xlabel("Customer State", fontsize=11)
ax.set_ylabel("Total Revenue (BRL)", fontsize=11)
ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x, pos: f'{x*1e-6:.1f}M' if x >= 1e6 else f'{x*1e-3:.0f}K'))

st.pyplot(fig)

st.divider()

# 6. Visualisasi Pertanyaan 3: Analisis RFM (Recency, Frequency, Monetary)
st.subheader("👥 Best Customers Based on RFM Parameters")

fig, ax = plt.subplots(nrows=1, ncols=3, figsize=(20, 5))
colors_rfm = ["#7209B7"] * 5

# Recency
top_recency = rfm_df.sort_values(by="recency", ascending=True).head(5)
sns.barplot(
    y="recency", x="short_customer_id", data=top_recency, 
    palette=colors_rfm, hue="short_customer_id", legend=False, ax=ax[0]
)
ax[0].set_ylabel("Days Ago", fontsize=11)
ax[0].set_xlabel("Customer ID (Short)", fontsize=11)
ax[0].set_title("By Recency (Days Ago)", loc="center", fontsize=13)
ax[0].tick_params(axis='x', rotation=45, labelsize=10)
ax[0].set_ylim(0, max(top_recency['recency'].max() + 5, 5))
ax[0].bar_label(ax[0].containers[0], fmt='%d days', padding=3, fontsize=9)

# Frequency
top_freq = rfm_df.sort_values(by="frequency", ascending=False).head(5)
sns.barplot(
    y="frequency", x="short_customer_id", data=top_freq, 
    palette=colors_rfm, hue="short_customer_id", legend=False, ax=ax[1]
)
ax[1].set_ylabel("Total Orders", fontsize=11)
ax[1].set_xlabel("Customer ID (Short)", fontsize=11)
ax[1].set_title("By Frequency", loc="center", fontsize=13)
ax[1].tick_params(axis='x', rotation=45, labelsize=10)
ax[1].bar_label(ax[1].containers[0], padding=3, fontsize=9)

# Monetary
top_monetary = rfm_df.sort_values(by="monetary", ascending=False).head(5)
sns.barplot(
    y="monetary", x="short_customer_id", data=top_monetary, 
    palette=colors_rfm, hue="short_customer_id", legend=False, ax=ax[2]
)
ax[2].set_ylabel("Total Spent (BRL)", fontsize=11)
ax[2].set_xlabel("Customer ID (Short)", fontsize=11)
ax[2].set_title("By Monetary (BRL)", loc="center", fontsize=13)
ax[2].tick_params(axis='x', rotation=45, labelsize=10)
ax[2].bar_label(ax[2].containers[0], fmt='%.0f', padding=3, fontsize=9)

st.pyplot(fig)

st.caption("Copyright © Erlangga Juni Saputra 2026")