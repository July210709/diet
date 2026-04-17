import streamlit as st
import pandas as pd
import random
from datetime import date, timedelta
import matplotlib.pyplot as plt

# ---------- 工具函数 ----------
def load_food_db(path="food_database.xlsx"):
    return pd.read_excel(path)

def calculate_bmr(weight, height, age, sex):
    s = 5 if sex.lower() == "male" else -161
    return 10*weight + 6.25*height - 5*age + s

def calculate_tdee(bmr, activity_factor):
    return bmr * activity_factor

def generate_meal_plan(food_db, target_calories):
    meals = []
    total_calories = 0
    attempts = 0
    while total_calories < target_calories * 0.95 and attempts < 100:
        food = food_db.sample(1).iloc[0]
        if total_calories + food['calories'] <= target_calories * 1.05:
            meals.append(food['name'])
            total_calories += food['calories']
        attempts += 1
    return meals, total_calories

def calculate_macros(food_db, meals):
    df = food_db[food_db['name'].isin(meals)]
    protein = df['protein'].sum()
    carbs = df['carbs'].sum()
    fat = df['fat'].sum()
    return protein, carbs, fat

def save_log(date_str, weight, meals, total_calories, protein, carbs, fat, filename="daily_log.xlsx"):
    df = pd.DataFrame({
        "date": [date_str],
        "weight": [weight],
        "meals": [str(meals)],
        "calories": [total_calories],
        "protein": [protein],
        "carbs": [carbs],
        "fat": [fat]
    })
    try:
        log = pd.read_excel(filename)
        log = pd.concat([log, df], ignore_index=True)
    except FileNotFoundError:
        log = df
    log.to_excel(filename, index=False)

def plot_weight_trend(filename="daily_log.xlsx"):
    try:
        log = pd.read_excel(filename)
        log['date'] = pd.to_datetime(log['date'])
        fig, ax = plt.subplots()
        ax.plot(log['date'], log['weight'], marker='o')
        ax.set_xlabel("日期")
        ax.set_ylabel("体重(kg)")
        ax.set_title("体重变化趋势")
        ax.grid(True)
        return fig
    except FileNotFoundError:
        st.warning("日志文件不存在，请先记录体重。")
        return None

# ---------- Streamlit 页面 ----------
st.title("🏋️ 个性化减肥食谱规划器")

weight = st.number_input("请输入今天体重(kg):", min_value=30.0, max_value=200.0, value=100.0)
height = st.number_input("请输入身高(cm):", min_value=100.0, max_value=250.0, value=175.0)
age = st.number_input("请输入年龄:", min_value=10, max_value=100, value=30)
sex = st.selectbox("性别:", ["male", "female"])
activity_factor = st.slider("活动水平 (1.2-1.725):", min_value=1.2, max_value=1.725, value=1.4, step=0.05)
days = st.number_input("生成几天食谱计划?", min_value=1, max_value=14, value=1)
target_calories_deficit = st.number_input("每日热量缺口(kcal, 默认700):", value=700)

if st.button("生成食谱"):

    bmr = calculate_bmr(weight, height, age, sex)
    tdee = calculate_tdee(bmr, activity_factor)
    target_calories = tdee - target_calories_deficit
    st.info(f"每日目标热量: {target_calories:.2f} kcal")

    food_db = load_food_db()

    for d in range(days):
        meal_date = date.today() + timedelta(days=d)
        meals, total_calories = generate_meal_plan(food_db, target_calories)
        protein, carbs, fat = calculate_macros(food_db, meals)

        st.subheader(f"{meal_date} 推荐食谱")
        meal_table = pd.DataFrame({"食材": meals})
        st.table(meal_table)
        st.write(f"总热量: {total_calories:.2f} kcal")
        st.write(f"蛋白质: {protein:.1f}g, 碳水: {carbs:.1f}g, 脂肪: {fat:.1f}g")

        # 替换食材
        for i, item in enumerate(meals):
            if st.button(f"替换 {item} ({meal_date})"):
                new_food = food_db.sample(1).iloc[0]['name']
                meals[i] = new_food
                total_calories = sum(food_db[food_db['name'].isin(meals)]['calories'])
                protein, carbs, fat = calculate_macros(food_db, meals)
                st.success(f"已替换为 {new_food}")
                st.write(f"总热量: {total_calories:.2f} kcal")
                st.write(f"蛋白质: {protein:.1f}g, 碳水: {carbs:.1f}g, 脂肪: {fat:.1f}g")

        save_log(str(meal_date), weight, meals, total_calories, protein, carbs, fat)
        st.success("日志已保存")

    st.subheader("📈 体重趋势图")
    fig = plot_weight_trend()
    if fig:
        st.pyplot(fig)