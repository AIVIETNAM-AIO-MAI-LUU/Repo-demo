import streamlit as st
import pandas as pd

st.title("Ứng dụng phân tích điểm số học sinh")

st.write(
    "App này cho phép tải lên file CSV chứa điểm Toán, Văn, Anh "
    "và tự động tính điểm trung bình, xếp loại Đạt/Chưa đạt."
)

uploaded_file = st.file_uploader("Tải lên file điểm học sinh CSV", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)

    st.write("Dữ liệu ban đầu:")
    st.dataframe(df)

    required_columns = ["Ten", "Toan", "Van", "Anh"]

    if all(col in df.columns for col in required_columns):
        df["Diem_trung_binh"] = df[["Toan", "Van", "Anh"]].mean(axis=1)

        df["Ket_qua"] = df["Diem_trung_binh"].apply(
            lambda x: "Đạt" if x >= 5 else "Chưa đạt"
        )

        st.write("Dữ liệu sau khi phân tích:")

        st.write("Thống kê chung:")

        diem_tb_lop = df["Diem_trung_binh"].mean()
        diem_cao_nhat = df["Diem_trung_binh"].max()
        diem_thap_nhat = df["Diem_trung_binh"].min()

        st.write("Điểm trung bình cả lớp:", round(diem_tb_lop, 2))
        st.write("Điểm trung bình cao nhất:", round(diem_cao_nhat, 2))
        st.write("Điểm trung bình thấp nhất:", round(diem_thap_nhat, 2))

        st.write("Số học sinh Đạt:")
        st.write((df["Ket_qua"] == "Đạt").sum())

        st.write("Số học sinh Chưa đạt:")
        st.write((df["Ket_qua"] == "Chưa đạt").sum())

        st.write("Học sinh có điểm trung bình cao nhất:")
        top_student = df[df["Diem_trung_binh"] == diem_cao_nhat]
        st.dataframe(top_student)

    else:
        st.error("File CSV cần có các cột: Ten, Toan, Van, Anh")

else:
    st.info("Vui lòng tải lên file CSV để bắt đầu.")