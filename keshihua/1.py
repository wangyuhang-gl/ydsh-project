import plotly.express as px

# 内置餐厅小费数据集
df = px.data.tips()

# 绘制散点图
fig = px.scatter(
    df,
    x="total_bill",        # X轴：总消费金额
    y="tip",               # Y轴：小费金额
    color="sex",           # 按性别分类着色（离散分类字段）
    template='plotly_dark',# 深色图表模板
    title="总消费与小费、性别之间的关系",
    # sex是离散分类（Male/Female），该参数不会生效
    color_continuous_scale=px.colors.diverging.Tealrose
)

# 展示图表
fig.show()