import datetime

# 获取当前时间
current_time = datetime.datetime.now()

# 打印当前时间
print("当前时间:", current_time)

# 格式化输出
formatted_time = current_time.strftime("%Y-%m-%d %H:%M:%S")
print("格式化时间:", formatted_time)