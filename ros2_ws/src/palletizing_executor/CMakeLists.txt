cmake_minimum_required(VERSION 3.8)
project(palletizing_executor)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# 寻找依赖包
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(palletizing_interfaces REQUIRED)
find_package(kuka_interfaces REQUIRED)

# 编译 C++ 节点
add_executable(executor_node src/task_publisher_node.cpp)

# 链接依赖
ament_target_dependencies(executor_node 
  rclcpp 
  rclcpp_action 
  palletizing_interfaces
  kuka_interfaces
)

# 安装规则
install(TARGETS
  executor_node
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()