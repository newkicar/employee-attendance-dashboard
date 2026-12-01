import pandas as pd
import numpy as np
import os
import json
from chinese_calendar import is_workday
import datetime

organization_config_path = os.environ.get(
    "OVERTIME_ORG_CONFIG",
    os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "organization_config.local.json"
    ),
)
with open(organization_config_path, encoding="utf-8") as config_file:
    organization_config = json.load(config_file)

departments = organization_config["departments"]
segments = organization_config["segments"]
center_labels = organization_config["center_labels"]


# 读取数据
def open_file_and_write(folder_path):
    file_list = os.listdir(folder_path)
    df_list = []

    for i, file_name in enumerate(file_list):
        df = pd.read_excel(os.path.join(folder_path, file_name),sheet_name="SAP考勤")
        df_list.append(df)  # 将每个 DataFrame 添加到 df_list 中

    # ignore_index=True 可以重置索引
    result_df = pd.concat(df_list, axis=0, ignore_index=True)
    return result_df


folder_path = organization_config["paths"]["attendance_folder"]
df_attendance = open_file_and_write(folder_path)

df_not_include = pd.read_excel(organization_config["paths"]["exclude_file"])
df_department = pd.read_excel(
    organization_config["paths"]["department_mapping_file"],
    usecols=["部门名称", "部门英文缩写", "中心"],
)

# Temporary


# 统一部门名称中的括号格式
# 创建中英文括号转换映射表（包含全角/半角情况）
bracket_mapping = str.maketrans(
    {
        "（": "(",  # 中文全角左括号
        "）": ")",  # 中文全角右括号
        "【": "(",  # 处理非常用括号（按需添加）
        "】": ")",
        "［": "(",
        "］": ")",
    }
)

# 应用转换（同时处理空值）
# 先删除"一级部门"列中有缺失值的行
# df_attendance = df_attendance.dropna(subset=["一级部门"])
df_attendance["一级部门"] = df_attendance["一级部门"].apply(
    lambda x: x.translate(bracket_mapping)
)

# 示例："部门示例A（地区）" -> "部门示例A(地区)"

# 处理指定部门的细分标签
large_customer_department = departments["large_customer"]
business_planning_department = departments["business_planning"]
japanese_segment = segments["japanese"]
independent_segment = segments["independent"]
outsourcing_segment = segments["outsourcing"]
product_segment = segments["product"]
project_segment = segments["project"]

mask_d1 = (df_attendance["一级部门"] == large_customer_department) & df_attendance[
    "二级部门"
].str.contains(japanese_segment)
df_attendance.loc[mask_d1, "一级部门"] = (
    large_customer_department + "-" + japanese_segment
)

mask_d2 = (df_attendance["一级部门"] == large_customer_department) & df_attendance[
    "二级部门"
].str.contains(independent_segment)
df_attendance.loc[mask_d2, "一级部门"] = (
    large_customer_department + "-" + independent_segment
)

mask_d2 = (df_attendance["一级部门"] == large_customer_department) & df_attendance[
    "二级部门"
].str.contains(outsourcing_segment)
df_attendance.loc[mask_d2, "一级部门"] = (
    large_customer_department + "-" + outsourcing_segment
)

# 处理另一部门的业务细分标签
mask_b1 = (
    (df_attendance["一级部门"] == business_planning_department)
    & df_attendance["二级部门"].str.contains(product_segment)
    & df_attendance["二级部门"].str.contains(japanese_segment)
)
df_attendance.loc[mask_b1, "一级部门"] = (
    business_planning_department + "-" + product_segment + "-" + japanese_segment
)

mask_b2 = (
    (df_attendance["一级部门"] == business_planning_department)
    & df_attendance["二级部门"].str.contains(product_segment)
    & df_attendance["二级部门"].str.contains(independent_segment)
)
df_attendance.loc[mask_b2, "一级部门"] = (
    business_planning_department + "-" + product_segment + "-" + independent_segment
)

mask_b2 = (
    (df_attendance["一级部门"] == business_planning_department)
    & df_attendance["二级部门"].str.contains(product_segment)
    & df_attendance["二级部门"].str.contains(outsourcing_segment)
)
df_attendance.loc[mask_b2, "一级部门"] = (
    business_planning_department + "-" + product_segment + "-" + outsourcing_segment
)

mask_b3 = (
    (df_attendance["一级部门"] == business_planning_department)
    & df_attendance["二级部门"].str.contains(project_segment)
    & df_attendance["二级部门"].str.contains(japanese_segment)
)
df_attendance.loc[mask_b3, "一级部门"] = (
    business_planning_department + "-" + project_segment + "-" + japanese_segment
)

mask_b4 = (
    (df_attendance["一级部门"] == business_planning_department)
    & df_attendance["二级部门"].str.contains(project_segment)
    & df_attendance["二级部门"].str.contains(independent_segment)
)
df_attendance.loc[mask_b4, "一级部门"] = (
    business_planning_department + "-" + project_segment + "-" + independent_segment
)

mask_b4 = (
    (df_attendance["一级部门"] == business_planning_department)
    & df_attendance["二级部门"].str.contains(project_segment)
    & df_attendance["二级部门"].str.contains(outsourcing_segment)
)
df_attendance.loc[mask_b4, "一级部门"] = (
    business_planning_department + "-" + project_segment + "-" + outsourcing_segment
)

# df_attendance.to_excel(r"../temporary.xlsx")

# 新增辅助列

# 统一管理部门名称
df_attendance["一级部门"] = df_attendance["一级部门"].replace(
    {departments["executive_office"]: departments["management_label"]}
)

# 整合“中心”
df = pd.merge(
    left=df_attendance,
    right=df_department,
    left_on="一级部门",
    right_on="部门名称",
    how="left",
)

# 填充空值
df.fillna(0)


# 添加列“大中心”
def classify_center(x):
    if center_labels["research"] in x:
        return center_labels["research"]
    elif center_labels["manufacturing_keyword"] in x:
        return center_labels["manufacturing"]
    elif center_labels["business"] in x:
        return center_labels["business"]
    else:
        return center_labels["functional"]


# 这里容易报错，导出数据看看原因，如果全部导出太浪费资源，只导致报错的行导出
# 加个判断，当“中心”存在空值时才导出
null_mask = df["中心"].isnull()
diagnostic_output = organization_config["paths"].get("diagnostic_output_file")
if diagnostic_output and null_mask.any():
    df[null_mask].to_excel(diagnostic_output, index=False)

df["大中心"] = df["中心"].apply(classify_center)
# 整理“岗级”，把“级”字去掉
df["岗级"] = df["岗级"].map(lambda x: str(x).split("级")[0])
# 添加列“大级别”
df["大级别"] = df["岗级"].map(lambda x: str(x).split(".")[0])
# 添加列“白领蓝领”
# df['白领蓝领'] = df.apply(lambda row: '间接' if ('Salary' in row['编制类型']) or ('办公室' in row['编制类型']) or (
#     '蓝领实习生' in row['编制类型'] and '5.' in row['岗级']) or ('外包' in row['编制类型'] and not row['员工编号'] >= 200000) else '直接', axis=1)
df["白领蓝领"] = df.apply(
    lambda row: (
        "白领"
        if (
            (row["编制类型"] == "Salary")
            or (("外包" in row["编制类型"]) and (row["员工编号"] < 200000))
        )
        else "蓝领"
    ),
    axis=1,
)
# 添加列“迟到和早退”
df["迟到和早退"] = df["迟到次数"] + df["早退次数"]
# 添加“考勤年份”
df["考勤年份"] = df["考勤日期"].dt.year
# 添加“考勤月份”
df["考勤月份"] = df["考勤日期"].dt.month
# 添加筛选用的列“考勤月份_辅助”
df["考勤月份_辅助"] = df["考勤月份"]
# 工号姓名
df["工号姓名"] = df["员工编号"].astype("str") + " " + df["姓名"]
# 员工职级


def staff_level(row):
    if row["大级别"] in (["2", "3"]):
        return "2-3"
    elif row["大级别"] == "4" or (row["大级别"] == "5" and "Hourly" in row["编制类型"]):
        return "4-5_Hourly"
    elif row["大级别"] == "5" and "Salary" in row["编制类型"]:
        return "5_Indirect Salary"
    elif row["大级别"] == "nan":
        return "其他(如:政府)"
    else:
        return row["大级别"]


df["员工职级"] = df.apply(staff_level, axis=1)

# 删除不统计的人

# 长期派驻西威的人
df["考勤日期"] = pd.to_datetime(df["考勤日期"])
df_not_include["开始日期"] = pd.to_datetime(df_not_include["开始日期"])
df_not_include["结束日期"] = pd.to_datetime(df_not_include["结束日期"])
for index, row in df_not_include.iterrows():
    df = df[
        ~(
            (df["员工编号"] == row["工号"])
            & (
                (df["考勤日期"] >= row["开始日期"])
                & (df["考勤日期"] <= row["结束日期"])
            )
        )
    ]
# 删除员工编号小于200000且编制类型为外包的人（政府的）
df = df[
    ~((df["员工编号"].astype(int) < 200000) & (df["编制类型"].str.contains("外包")))
]
# 请了（陪)产假的人
df["辅助"] = df.groupby(["员工编号", "考勤月份"])["(陪)产假小时数"].transform("max")
df = df[df["辅助"] == 0]
# 请了流产假的人
df["辅助"] = df.groupby(["员工编号", "考勤月份"])["流产假小时数"].transform("max")
df = df[df["辅助"] == 0]
# 请了哺乳假的人
df["辅助"] = df.groupby(["员工编号", "考勤月份"])["哺乳假小时数"].transform("max")
df = df[df["辅助"] == 0]
# 请了工伤假的人
df["辅助"] = df.groupby(["员工编号", "考勤月份"])["工伤小时数"].transform("max")
df = df[df["辅助"] == 0]
# 请了婚假的人
df["辅助"] = df.groupby(["员工编号", "考勤月份"])["婚假小时数"].transform("max")
df = df[df["辅助"] == 0]
# 白领实习生(编制为“实习生”，且工号为110/120开头)
df = df[
    ~((df["编制类型"].str.contains("实习生")) & (df["员工编号"].astype(int) < 200000))
]
# 外包蓝领(编制为“外包”，且工号为210/211开头)
df = df[
    ~((df["编制类型"].str.contains("外包")) & (df["员工编号"].astype(int) >= 200000))
]
# 派驻的领导
df = df[df["岗级"] != "派驻"]
df["岗级"] = df["岗级"].astype(float)
df["岗级"] = df["岗级"].fillna(0.0)
# 9级及以上不打卡的
df = df[df["岗级"] < 9.0]
# （大）客户部门的人不打卡
df = df[~df["一级部门"].str.contains(large_customer_department, na=False)]
# 当月入职的
df = df[
    ~(
        (df["入职日期"].dt.year == df["考勤日期"].dt.year)
        & (df["入职日期"].dt.month == df["考勤日期"].dt.month)
    )
]
# 当月离职的（注意系统标注1号离职，说明是上个月最后一天离职的）
# 将离职日期转换为datetime格式并减去1天
df["离职日期"] = pd.to_datetime(df["离职日期"]) - pd.Timedelta(days=1)
# 优化：使用to_period比较年月，处理跨月/跨年情况
df = df[df["离职日期"].dt.to_period("M") != df["考勤日期"].dt.to_period("M")]

# 数据测算

# 个人月总加班时长
df["个人月总加班时长"] = df.groupby(["员工编号", "考勤年份", "考勤月份"])[
    "当日加班时长"
].transform("sum")
# 部门日均加班时长
df["部门日均加班时长"] = df.groupby(["一级部门", "考勤日期"])["当日加班时长"].transform(
    "mean"
)
# 部门月人均加班时长
df["部门月人均加班时长"] = df.groupby(["一级部门", "考勤年份", "考勤月份"])[
    "个人月总加班时长"
].transform("mean")
# 中心日均加班时长
df["中心日均加班时长"] = df.groupby(["中心", "考勤日期"])["当日加班时长"].transform(
    "mean"
)
# 中心月人均加班时长
df["中心月人均加班时长"] = df.groupby(["中心", "考勤年份", "考勤月份"])[
    "个人月总加班时长"
].transform("mean")
# 公司日均加班时长
df["公司日均加班时长"] = df.groupby(["考勤日期"])["当日加班时长"].transform("mean")
# 公司月人均加班时长
df["公司月人均加班时长"] = df.groupby(["考勤年份", "考勤月份"])[
    "个人月总加班时长"
].transform("mean")
# 白领蓝领日均加班时长
df["白领蓝领日均加班时长"] = df.groupby(["白领蓝领", "考勤日期"])[
    "当日加班时长"
].transform("mean")
# 白领蓝领月人均加班时长
df["白领蓝领月人均加班时长"] = df.groupby(["白领蓝领", "考勤年份", "考勤月份"])[
    "个人月总加班时长"
].transform("mean")
# 白领员工和蓝领员工分别计算月人均加班时长
df_collar_pivot_table = pd.pivot_table(
    df,
    index=["考勤年份", "考勤月份"],
    columns="白领蓝领",
    values="个人月总加班时长",
    aggfunc="mean",
)
df = df.merge(df_collar_pivot_table, on=["考勤年份", "考勤月份"], how="left")
df = df.rename(
    columns={"白领": "白领员工月人均加班时长", "蓝领": "蓝领员工月人均加班时长"}
)

# 月加班人数占比
# 某人是否加班
df["当月是否加班"] = df.groupby(["员工编号", "考勤年份", "考勤月份"])[
    "个人月总加班时长"
].transform("max")
df["当月是否加班"] = df["当月是否加班"].apply(lambda x: 1 if x > 0 else 0)
# 部门月加班人数
df["部门月加班人数"] = (
    df[df["当月是否加班"] == 1]
    .groupby(["一级部门", "考勤年份", "考勤月份"])["员工编号"]
    .transform("nunique")
)
# 部门月总人数
df["部门月总人数"] = df.groupby(["一级部门", "考勤年份", "考勤月份"])[
    "员工编号"
].transform("nunique")
# 部门月加班人数占比
df["部门月加班人数占比"] = df["部门月加班人数"] / df["部门月总人数"]
# 中心月加班人数
df["中心月加班人数"] = (
    df[df["当月是否加班"] == 1]
    .groupby(["中心", "考勤年份", "考勤月份"])["员工编号"]
    .transform("nunique")
)
# 中心月总人数
df["中心月总人数"] = df.groupby(["中心", "考勤年份", "考勤月份"])["员工编号"].transform(
    "nunique"
)
# 中心月加班人数占比
df["中心月加班人数占比"] = df["中心月加班人数"] / df["中心月总人数"]
# 公司月总人数
df["公司月总人数"] = df.groupby(["考勤年份", "考勤月份"])["员工编号"].transform(
    "nunique"
)
# 白领蓝领月总人数
df["白领蓝领月总人数"] = df.groupby(["白领蓝领", "考勤年份", "考勤月份"])[
    "员工编号"
].transform("nunique")

# 出勤率
# 员工当日出勤率
df_except_rest_days = df[~df["班次"].str.contains("假日|休息日")].copy()
df_except_rest_days["员工当日出勤率"] = (
    df_except_rest_days["工作时长"]
    + df_except_rest_days["出差小时数"]
    + df_except_rest_days["外勤小时数"]
    + df_except_rest_days["放工小时数"]
    - df_except_rest_days["当日加班时长"]
) / (df_except_rest_days["当日工作时长（含请假）"] + df_except_rest_days["旷工小时数"]- df_except_rest_days["当日加班时长"])
# 员工月出勤率
grouped = (
    df_except_rest_days.groupby(["员工编号", "考勤年份", "考勤月份"])[
        ["工作时长", "出差小时数", "外勤小时数", "当日工作时长（含请假）", "旷工小时数"]
    ]
    .sum()
    .reset_index()
)
grouped["员工月出勤率"] = (
    grouped["工作时长"] + grouped["出差小时数"] + grouped["外勤小时数"]
) / (grouped["当日工作时长（含请假）"] + grouped["旷工小时数"])
# 结果整合
df_merged = df.merge(
    df_except_rest_days[["员工编号", "考勤日期", "员工当日出勤率"]],
    on=["员工编号", "考勤日期"],
    how="left",
)
df_merged = df_merged.merge(
    grouped[["员工编号", "考勤年份", "考勤月份", "员工月出勤率"]],
    on=["员工编号", "考勤年份", "考勤月份"],
    how="left",
)

# 部门月出勤率
df_merged["部门当日出勤率"] = df_merged.groupby(["一级部门", "考勤日期"])[
    "员工当日出勤率"
].transform("mean")

# 进一步处理
# 把旷工的0和迟到早退的0替换成pd.NA
# 旷工小时数为0的替换成空值
df_merged["旷工小时数"] = df_merged["旷工小时数"].replace(0, pd.NA)
# 迟到次数为0的替换成空值
df_merged["迟到次数"] = df_merged["迟到次数"].replace(0, pd.NA)
# 早退次数为0的替换成空值
df_merged["早退次数"] = df_merged["早退次数"].replace(0, pd.NA)
# 迟到和早退为0的替换成空值
df_merged["迟到和早退"] = df_merged["迟到和早退"].replace(0, pd.NA)

# 最近连续2个月加班时长超过60h
# 先把最近两个月筛出来
df_merged["考勤年月"] = (
    df_merged["考勤年份"].astype(str)
    + "-"
    + df_merged["考勤月份"].astype(str).str.zfill(2)
)
max_year_month = df_merged["考勤年月"].max()
# last_two_months = pd.date_range(
#     end=max_year_month, periods=2, freq='M').strftime('%Y-%m').tolist()
last_two_months = (
    pd.date_range(end=max_year_month, periods=2, freq="MS").strftime("%Y-%m").tolist()
)
df_filterd = df_merged[df_merged["考勤年月"].isin(last_two_months)]
# 转换成pivot table筛选两个月加班都大于60小时的人，标是，其他标否
last_two_months_overtime_pivot_table = pd.pivot_table(
    df_filterd,
    index=["工号姓名"],
    columns="考勤年月",
    values="当日加班时长",
    aggfunc="sum",
    fill_value=0,
).reset_index()
last_two_months_overtime_pivot_table["近两个月加班时长大于60小时"] = (
    last_two_months_overtime_pivot_table.apply(
        lambda x: (
            "是"
            if (x[last_two_months[0]] >= 60 and x[last_two_months[1]] >= 60)
            else "否"
        ),
        axis=1,
    )
)
last_two_months_overtime_pivot_table = last_two_months_overtime_pivot_table.melt(
    id_vars=["工号姓名", "近两个月加班时长大于60小时"],
    value_vars=last_two_months,
    var_name="考勤年月",
    value_name="加班时长",
)
df_merged = df_merged.merge(
    last_two_months_overtime_pivot_table, on=["工号姓名", "考勤年月"], how="left"
)


# 日均加班小于0.5h和1h的名单
# 计算当月工作日天数（含法定节假日和调休识别）
def count_workdays_in_month(year, month):
    """
    计算指定年月的有效工作日天数
    - 排除：周六、周日、法定节假日
    - 包含：调休补班日（周末上班）
    """
    # 获取该月最后一天
    if month == 12:
        last_day = datetime.date(year + 1, 1, 1) - datetime.timedelta(days=1)
    else:
        last_day = datetime.date(year, month + 1, 1) - datetime.timedelta(days=1)

    days_in_month = last_day.day
    workdays = 0

    for day in range(1, days_in_month + 1):
        current_date = datetime.date(year, month, day)
        if is_workday(current_date):
            workdays += 1

    return workdays


# 为每条记录添加"当月工作日天数"列
df_merged["当月工作日天数"] = df_merged.apply(
    lambda row: count_workdays_in_month(int(row["考勤年份"]), int(row["考勤月份"])),
    axis=1,
)

# 个人月日均加班时长 = 个人月总加班时长 ÷ 当月工作日天数
df_merged["个人月日均加班时长"] = (
    df_merged["个人月总加班时长"] / df_merged["当月工作日天数"]
)

df_merged["日均小于半小时"] = np.where(
    df_merged.groupby(["员工编号", "考勤年份", "考勤月份"])[
        "个人月日均加班时长"
    ].transform("mean")
    < 0.5,
    "是",
    "否",
)
df_merged["日均小于一小时"] = np.where(
    df_merged.groupby(["员工编号", "考勤年份", "考勤月份"])[
        "个人月日均加班时长"
    ].transform("mean")
    < 1,
    "是",
    "否",
)
df_merged["加班时长小于1小时的日均时长"] = (
    df_merged.groupby(["员工编号", "考勤年份", "考勤月份"])["个人月日均加班时长"]
    .transform("mean")
    .apply(lambda x: x if x < 1 else pd.NA)
)

# 除近两个月，其他月份只保留一条数据
df_last_two_months = df_merged[df_merged["考勤年月"].isin(last_two_months)]
df_before_last_two_months = df_merged[~df_merged.index.isin(df_last_two_months.index)]
df_before_last_two_months = df_before_last_two_months.drop_duplicates(
    subset=["考勤年份", "考勤月份"]
)
df_merged = pd.concat([df_before_last_two_months, df_last_two_months])

# 考勤年份加上“年”
df_merged["考勤年份"] = df_merged["考勤年份"].astype("str") + "年"
# 考勤月份加上“月”
df_merged["考勤月份"] = df_merged["考勤月份"].astype("str") + "月"

# 区分两个公司中重名的中心
# 定义目标公司名
company_a = organization_config["companies"]["a"]
company_b = organization_config["companies"]["b"]
company_b_suffix = organization_config["companies"]["b_suffix"]
# 获取公司A的中心集合
center_a = set(df_merged[df_merged["公司"] == company_a]["中心"])
# 获取公司B的中心集合
center_b = set(df_merged[df_merged["公司"] == company_b]["中心"])
# 找出重名中心
common_centers = center_a & center_b


# 定义修改后缀的函数
def add_company_b_center_suffix(row):
    if row["公司"] == company_b and row["中心"] in common_centers:
        return f"{row['中心']}{company_b_suffix}"
    return row["中心"]


# 应用修改
df_merged["中心"] = df_merged.apply(add_company_b_center_suffix, axis=1)


# 调整大中心
# 获取公司A的中心集合
big_center_a = set(df_merged[df_merged["公司"] == company_a]["大中心"])
# 获取公司B的中心集合
big_center_b = set(df_merged[df_merged["公司"] == company_b]["大中心"])
# 找出重名中心
common_centers = big_center_a & big_center_b


# 定义修改后缀的函数F
def add_company_b_big_center_suffix(row):
    if row["公司"] == company_b and row["大中心"] in common_centers:
        return f"{row['大中心']}{company_b_suffix}"
    return row["大中心"]


# 应用修改
df_merged["大中心"] = df_merged.apply(add_company_b_big_center_suffix, axis=1)

# 区分两个公司中重名的部门
# 获取公司A的部门集合
dept_a = set(df_merged[df_merged["公司"] == company_a]["一级部门"])
# 获取公司B的部门集合
dept_b = set(df_merged[df_merged["公司"] == company_b]["一级部门"])
# 找出重名部门
common_depts = dept_a & dept_b


# 定义修改后缀的函数
def add_company_b_department_suffix(row):
    if row["公司"] == company_b and row["一级部门"] in common_depts:
        return f"{row['一级部门']}{company_b_suffix}"
    return row["一级部门"]


# 应用修改
df_merged["一级部门"] = df_merged.apply(add_company_b_department_suffix, axis=1)

# 选出有用的列并存储

df_filtered = df_merged[
    [
        "地区",
        "公司",
        "中心",
        "大中心",
        "一级部门",
        "二级部门",
        "三级部门",
        "编制类型",
        "员工职级",
        "员工编号",
        "姓名",
        "工号姓名",
        "岗级",
        "大级别",
        "白领蓝领",
        "岗位",
        "入职日期",
        "考勤日期",
        "考勤年份",
        "考勤月份",
        "考勤月份_辅助",
        "补卡次数",
        "漏打卡次数",
        "早退次数",
        "迟到次数",
        "迟到和早退",
        "夜班次数",
        "工作日加班",
        "双休加班",
        "法定加班",
        "旷工小时数",
        "当日加班时长",
        "白领员工月人均加班时长",
        "蓝领员工月人均加班时长",
        "部门月加班人数占比",
        "中心月加班人数占比",
        "员工当日出勤率",
        "部门当日出勤率",
        "部门月总人数",
        "中心月总人数",
        "公司月总人数",
        "白领蓝领月总人数",
        "日均小于半小时",
        "日均小于一小时",
        "加班时长小于1小时的日均时长",
        "近两个月加班时长大于60小时",
    ]
]

# 储存文件
output_file = organization_config["paths"]["output_file"]
os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)
df_filtered.to_excel(output_file, index=False)  # index=False 可以不保存索引
