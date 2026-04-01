import streamlit as st
import google.generativeai as genai
from PIL import Image

# ページの設定
st.set_page_config(page_title="CLEAR 爆速採点くん AI", layout="centered")

# ==========================================
# ★ 裏技：CSSを使って英語ボタンを日本語に強制変更
# ==========================================
st.markdown("""
    <style>
    button[aria-label="Take Photo"] span { display: none !important; }
    button[aria-label="Take Photo"]::after { content: "📸 撮影する" !important; font-weight: bold; display: block; }
    button[aria-label="Clear photo"] span { display: none !important; }
    button[aria-label="Clear photo"]::after { content: "🗑️ 撮り直す" !important; font-weight: bold; display: block; }
    </style>
""", unsafe_allow_html=True)

st.title("📝 CLEAR 爆速採点くん AI (Gemini搭載)")

# ==========================================
# APIキーの読み込み
# ==========================================
try:
    api_key = st.secrets["GEMINI_API_KEY"]
except KeyError:
    st.error("裏側の設定ファイル（secrets.toml）にAPIキーが見つかりません！")
    st.stop()

genai.configure(api_key=api_key)

# ==========================================
# ★ 新機能：使えるAIモデルをリスト化して画面で選べるようにする！
# ==========================================
try:
    # あなたのAPIキーで現在使えるすべてのAIモデルを取得
    model_list = [m.name.replace('models/', '') for m in genai.list_models() if 'generateContent' in m.supported_generation_methods]
except Exception as e:
    st.error(f"AIの準備中にエラーが発生しました。詳細: {e}")
    st.stop()

# 画面の左側（サイドバー）に選択メニューを作成
st.sidebar.title("⚙️ AIモデル設定")
selected_model = st.sidebar.selectbox("使用するAIを選択してください", model_list)
st.sidebar.write("※「429エラー」が出た場合は、ここから別のモデル（gemini-pro や gemini-1.5-flash、gemini-2.0-flash など）を選んで試してみてください。")

# ==========================================
# 画面のレイアウト
# ==========================================
st.write("---")
st.subheader("① 「模範解答」を登録する")
master_file = st.camera_input("模範解答をカメラで撮影", key="key_cam") or st.file_uploader("または模範解答のファイル(画像/PDF)をアップロード", type=["jpg", "jpeg", "png", "pdf"], key="key_up")

st.write("---")
st.subheader("② 「解答用紙」を採点する")
student_file = st.camera_input("解答用紙をカメラで撮影", key="stu_cam") or st.file_uploader("または解答用紙のファイル(画像/PDF)をアップロード", type=["jpg", "jpeg", "png", "pdf"], key="stu_up")

# ①と②の両方が揃ったら採点ボタンを表示
if master_file and student_file:
    st.write("---")
    if st.button("✨ AIで自動採点する！", use_container_width=True):
        
        with st.spinner(f'AI（{selected_model}）が資料を読み解いて採点中です...'):
            try:
                def prepare_file(uploaded_file):
                    if hasattr(uploaded_file, 'name') and uploaded_file.name.lower().endswith('.pdf'):
                        return {"mime_type": "application/pdf", "data": uploaded_file.getvalue()}
                    else:
                        return Image.open(uploaded_file)
                        
                master_data = prepare_file(master_file)
                student_data = prepare_file(student_file)

                # 画面で選んだモデルを使用する
                model = genai.GenerativeModel(selected_model)
                
                prompt = """
                あなたは優秀な採点アシスタントです。
                提出された1つ目の資料は「模範解答」です。
                提出された2つ目の資料は「解答用紙」です。

                以下の指示に従って、厳密かつ丁寧に採点を行ってください。
                1. 模範解答から、各問題の正解を読み取ってください。
                2. 解答用紙から、解答を読み取ってください。
                3. 両者を比較し、正誤判定を行ってください。
                4. 以下のフォーマットで出力してください。
                   - 【合計点数】（100点満点換算など、問題数に合わせて適切に）
                   - 【採点詳細】（Q1: 〇 解答: A, 正解: A ... のように全問出力）
                   - 【AIからのフィードバック】（間違えた傾向を踏まえた、温かいアドバイスを1〜2行で）
                """
                
                response = model.generate_content([prompt, master_data, student_data])
                
                st.success(f"{selected_model} による採点が完了しました！")
                st.write(response.text)

            except Exception as e:
                st.error(f"エラーが発生しました。詳細: {e}")