"""
重复的数据不再记录 :一条葡萄酒数据由 11 个数字组成（11 个理化指标）。先把第一条记下来；以后每来一条，就和已经记下的逐条比较，11 个数字全都一样，就认为雷同、不记录；只要有一个不一样，就存进去。
"""
# saved 用来保存已经记录的数据，每个元素是一条 11 个数的列表
saved=[]
"""比较两条数据：11 个数是不是全都一样。"""
def is_same(a,b):
    """比较两条数据：11 个数是不是全都一样。"""
    for i in range(len(a)):
        if a[i]!=b[i]:
            return False        # 只要有一个不同，就不是重复
    return True                 # 全都一样，才算重复
def add_record(record):
    """加入一条新数据；和已记录的雷同就跳过。
    返回值：True 表示记录了，False 表示重复被跳过。
    """
    for old in saved:
        if is_same(old,record):
            return False
    saved.append(record)
    return True
def show_all():
    """打印目前记录下来的全部数据。"""
    print("已记录 %d 条数据："%len(saved))
    for i in range(len(saved)):
        print("  第 %d 条："%(i+1),saved[i])

if __name__=="__main__":
    # 演示用的四批数据：前三条互不相同，第四条和第 2 条完全相同
    batches=[
        [7.4,0.70,0.00,1.9,0.076,11.0,34.0,0.9978,3.51,0.56,9.4],
        [7.8,0.88,0.00,2.6,0.098,25.0,67.0,0.9968,3.20,0.68,9.8],
        [7.8,0.76,0.04,2.3,0.092,15.0,54.0,0.9970,3.26,0.65,9.8],
        [7.8,0.88,0.00,2.6,0.098,25.0,67.0,0.9968,3.20,0.68,9.8],
    ]

    skipped=0
    for k in range(len(batches)):
        ok=add_record(batches[k])
        if ok:
            print("第 %d 条：新数据，已记录"%(k+1))
        else:
            skipped+=1
            print("第 %d 条：与已有数据完全相同，跳过"%(k+1))

    print()
    show_all()
    print()
    print("一共进来 %d 条，记录 %d 条，跳过 %d 条"%(len(batches),len(saved),skipped))

    # 如果想自己一条条输入，把下面几行前面的 # 去掉即可
    # while True:
    #     line=input("输入 11 个数（用空格隔开，直接回车结束）：")
    #     if line.strip()=="":
    #         break
    #     record=[float(x) for x in line.split()]
    #     if len(record)!=11:
    #         print("必须是 11 个数，请重新输入")
    #         continue
    #     if add_record(record):
    #         print("已记录")
    #     else:
    #         print("重复，跳过")
