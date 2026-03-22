# ① ライブラリのインポート
import streamlit as st
import json
import os 
# ==========================================
# Week3で作成したモジュールをインポート
# ==========================================
from crawler import crawl_url 
from search_fulltext import search_fulltext

# ③ ページ設定・タイトル
st.set_page_config(page_title='Tech0 Search v0.2', page_icon="🔍", layout="wide")

# ==========================================
# JSONファイルのパス設定と読み書き関数
# ==========================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, "pages.json")


@st.cache_data
def load_pages():
    try:
        with open(JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save_pages(pages):
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(pages, f, ensure_ascii=False, indent=2)

# マスターデータの読み込み
pages = load_pages()

# ==========================================
# メイン画面の構築
# ==========================================
st.title('Tech0 Search v0.2')

# ④ タブを作る
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "🔍 検索", 
        "🔗 URLから自動登録(単体)",
        "🔗🔗 URLから自動登録(複数)", 
        "📋 登録データ一覧",
    ]
)
pages = load_pages()

# ------------------------------------------
# 【タブ1】検索画面 (Week 3: 全文検索対応)
# ------------------------------------------
with tab1:
        st.markdown("### キーワードでサイトを検索")
        search_query = st.text_input("キーワード", label_visibility="collapsed", placeholder="例：Python, 趣味, AI...")
        search_button = st.button("検索")

        if search_button:
            if search_query:
                results = search_fulltext(search_query, pages)
                st.write(f"**{len(results)}件** のサイトが見つかりました。")
                st.markdown("---")

                if len(results) > 0:
                    for row in results:
                        site_title = row.get('title', '') or row.get('author', 'No Title')
                        st.subheader(f"{site_title} （🔥 {row['match_count']}回ヒット）")
                        st.markdown(f"[サイトを見る]({row.get('url', '#')})")
                        st.caption(row.get('preview', ''))
                        st.markdown("---")
                else:
                    st.info("一致するサイトは見つかりませんでした。")
            else:
                st.warning("検索キーワードを入力してください。")
                
# ------------------------------------------
# 【タブ2】URLから自動登録(単体)
# ------------------------------------------
with tab2:
    st.markdown("### Webページを1件自動取得")
    single_url = st.text_input("取得したいURLを入力してください")

    if st.button("自動登録を開始"):
        if single_url:
            with st.spinner("情報を取得中..."):
                # クローラーモジュールの呼び出し
                new_page_data = crawl_url(single_url)

                if new_page_data.get("crawl_status") == "success":
                    # IDの付与と保存
                    new_page_data["id"] = len(pages) + 1
                    pages.append(new_page_data)
                    save_pages(pages)

                    st.cache_data.clear()
                    st.success(
                        f"「{new_page_data.get('title')}」の登録が完了しました！"
                    )
                else:
                    st.error(f"取得に失敗しました: {new_page_data.get('error')}")
        else:
            st.warning("URLを入力してください。")

# ------------------------------------------
# 【タブ3】URLから自動登録(複数)
# ------------------------------------------
with tab3:
    st.markdown("### 複数のWebページを一気に自動取得")
    urls_input = st.text_area("URLを改行区切りで入力してください", height=150)

    if st.button("一括登録を開始"):
        if urls_input.strip():
            # 改行で分割し、空行を除外してリスト化
            url_list = [url.strip() for url in urls_input.split("\n") if url.strip()]

            success_count = 0
            error_count = 0

            # プログレスバーの表示
            progress_text = "一括取得を実行中..."
            my_bar = st.progress(0, text=progress_text)

            for i, url in enumerate(url_list):
                new_page_data = crawl_url(url)
                if new_page_data.get("crawl_status") == "success":
                    new_page_data["id"] = len(pages) + 1
                    pages.append(new_page_data)
                    success_count += 1
                else:
                    error_count += 1

                # 進捗状況の更新
                progress = (i + 1) / len(url_list)
                my_bar.progress(progress, text=f"{i+1}/{len(url_list)} 件処理完了...")

            # 全件処理後に保存
            save_pages(pages)
            st.cache_data.clear()

            st.success(
                f"一括登録完了！ (成功: {success_count}件, 失敗: {error_count}件)"
            )
        else:
            st.warning("URLを入力してください。")

# ------------------------------------------
# 【タブ5】登録データ一覧 (編集・削除機能付き)
# ------------------------------------------
with tab4:
    st.markdown("### 登録済みページ一覧")

    for i, item in enumerate(pages):
        # 固定の'id'ではなく、ループの回数(i + 1)を使って綺麗に連番を振る
        with st.expander(
            f"{i + 1}. {item.get('title', 'No Title')}"
        ):

            # 1. 現在のデータ表示（Read）
            st.write(f"**URL:** {item.get('url')}")
            st.write(f"**カテゴリ:** {item.get('category')}")
            st.write(f"**担当者:** {item.get('author')}")
            st.write(f"**説明:** {item.get('description')}")
            if item.get("word_count"):
                st.write(f"**文字数:** {item.get('word_count')}語")

            st.divider()  # 区切り線
           
            # 2. 編集フォーム（Update）
            st.markdown("#### ✏️ データの修正")
            
            with st.form(key=f"edit_form_{i}"):
                edit_title = st.text_input("タイトル", value=item.get("title", ""))
                edit_author = st.text_input("担当者", value=item.get("author", ""))
                edit_desc = st.text_area("説明", value=item.get("description", ""))
                
                cat_options = ["自己紹介", "プロダクト", "事例", "その他", "未分類"]
                current_cat = item.get("category", "未分類")
                if current_cat not in cat_options:
                    cat_options.append(current_cat)
                    
                edit_category = st.selectbox(
                    "カテゴリ", cat_options, index=cat_options.index(current_cat)
                )
                
                submit_update = st.form_submit_button("更新する")
                
                if submit_update:
                    pages[i]["title"] = edit_title
                    pages[i]["author"] = edit_author
                    pages[i]["category"] = edit_category
                    pages[i]["description"] = edit_desc 
                    save_pages(pages)  
                    st.cache_data.clear()  
                    st.success("更新しました！")
                    st.rerun()  
            
            # 3. 削除ボタン（Delete）
            if st.button("🗑️ このデータを削除", key=f"delete_{i}"):
                pages.pop(i)
                save_pages(pages)
                st.cache_data.clear()
                st.success("削除しました！")
                st.rerun()