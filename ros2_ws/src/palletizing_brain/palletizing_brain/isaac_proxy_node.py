import rclpy
from rclpy.node import Node
import socket
import json
from palletizing_interfaces.srv import SpawnBoxes

class IsaacProxyNode(Node):
    def __init__(self):
        super().__init__('isaac_proxy_node')
        # 创建服务，供 master_node 调用
        self.srv = self.create_service(SpawnBoxes, '/isaac_spawn_cmd', self.proxy_callback)
        
        # 创建一个普通的 UDP 客户端来连接 Isaac Sim
        self.udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp_sock.settimeout(15.0)  # 最多等 Isaac Sim 3 秒钟
        
        self.get_logger().info("✅ 架构升级成功：Isaac 代理桥接节点已启动！提供 ROS 2 Service 接口。")

    def proxy_callback(self, request, response):
        self.get_logger().info("📦 收到算力大脑的 Service 请求，正在向 Isaac Sim 物理引擎转发...")
        try:
            # 1. 提取 JSON 数据，通过 UDP 扔给 Isaac Sim
            self.udp_sock.sendto(request.json_payload.encode('utf-8'), ("127.0.0.1", 9999))
            
            # 2. 阻塞等待 Isaac Sim 生成完毕后发回来的 "ACK" 信号
            data, _ = self.udp_sock.recvfrom(1024)
            
            if data == b"ACK":
                response.success = True
                response.message = "Isaac Sim 物理引擎执行完毕，箱子已生成！"
                self.get_logger().info("✅ Isaac Sim 执行成功，已向大脑返回响应！")
                return response
            else:
                response.success = False
                response.message = "收到未知回复"
                return response
                
        except socket.timeout:
            response.success = False
            response.message = "❌ 超时：Isaac Sim 未能在15秒内完成渲染，或物理引擎未启动！"
            self.get_logger().error(response.message)
            return response
        except Exception as e:
            response.success = False
            response.message = f"❌ 底层通讯异常: {e}"
            self.get_logger().error(response.message)
            return response

def main(args=None):
    rclpy.init(args=args)
    node = IsaacProxyNode()
    rclpy.spin(node)
    rclpy.shutdown()

if __name__ == '__main__':
    main()