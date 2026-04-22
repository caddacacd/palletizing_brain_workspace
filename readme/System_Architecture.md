
## 🏗️ 核心模块解析

### 1. 通信基石 (`palletizing_interfaces`)
定义了系统内部的“普通话”，确保跨语言节点间的精准数据交换。
* **`GetTask.srv` (Service):** 同步通信接口。C++ 向上级请求坐标。
  * **请求 (Request):** `order_id` (订单号), `box_index` (当前箱子索引)
  * **响应 (Response):** 箱子长宽高、起点 XYZ、终点 XYZ、该订单总箱数 (`target_qty`) 等。
* **`BoxTask.action` (Action):** 异步动作接口。C++ 向底层下达非阻塞指令。
  * **目标 (Goal):** `command_type` (1:生成, 0:抓取, 2:清理), 目标工位, 及对应的坐标数据。

### 2. 算力大脑 (`palletizing_brain` / Python)
大后方参谋部，负责读取本地主数据并推演物理世界的绝对坐标。
* **核心类:** `OrderManager` (负责解析 TXT/JSON，计算 3D 空间内的托盘排布阵列与几何中心)。
* **ROS 2 封装:** `master_node.py` 作为 Service Server。
* **分发策略:** 偶数订单分配至 1 号供料位 (`station_1`)，奇数订单分配至 2 号供料位 (`station_2`)。接到请求瞬间查表、计算并返回绝对坐标。

### 3. 前线指挥官 (`palletizing_executor` / C++)
自动化流水线中枢，负责连接算法与物理世界。
* **角色:** Service Client (向上请求) + Action Client (向下分发)。
* **状态机流转:**
  1. **请求总控:** 获取订单信息。
  2. **下发生成 (cmd=1):** 通知 Isaac Sim 生成满载垛型。
  3. **循环搬运 (cmd=0):** 遍历每一个箱子，向 Python 请求精准坐标，向机械臂下达抓取动作，**阻塞等待**机械臂返回 Success。
  4. **工位清理 (cmd=2):** 订单搬运完毕，清理残余，模拟 AGV 换料。

---

## 🔁 数据流转图

```mermaid
sequenceDiagram
    participant B as Python 算力大脑 (Service Server)
    participant C as C++ 指挥官 (Client)
    participant A as 底层机械臂 (Action Server)

    Note over C: 开始执行新订单 (如 Order 2)
    C->>B: [Service] 发送 order_id=2, box_index=1
    B-->>C: [Service] 返回 箱子尺寸、总数及 XYZ 坐标
    
    C->>A: [Action] cmd_type=1 (生成模型)
    A-->>C: [Action] Success (箱子已刷出)
    
    loop 遍历目标数量 (target_qty)
        C->>B: [Service] 请求第 N 个箱子最新坐标
        B-->>C: [Service] 返回 起点与终点 XYZ
        C->>A: [Action] cmd_type=0 (移动抓取)
        Note right of A: 机械臂执行物理运动
        A-->>C: [Action] Result: Succeeded
    end
    
    C->>A: [Action] cmd_type=2 (清理工位)
    A-->>C: [Action] Success
    Note over C: 休眠 5 秒，进入下一订单
```