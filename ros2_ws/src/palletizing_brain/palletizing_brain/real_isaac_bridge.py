from omni.isaac.kit import SimulationApp
simulation_app = SimulationApp({"headless": False}) 

import numpy as np
import socket
import json
import math  
import random  
import omni.usd
from pxr import UsdGeom, UsdPhysics, Gf
from omni.isaac.core.utils.stage import open_stage, is_stage_loading
from omni.isaac.core import World
from omni.isaac.core.objects import DynamicCuboid
from omni.isaac.core.prims import XFormPrim
from omni.isaac.core.materials import PhysicsMaterial  

def main():
    scene_path = "/root/palletizing_project/palletizing_project/isaac_sim_assets/assembly_isaac_sim.usd"
    print(f"⏳ 加载场景: {scene_path}")
    open_stage(usd_path=scene_path)
    
    simulation_app.update()
    while is_stage_loading():
        simulation_app.update()
        
    world = World()
    world.reset()
    world.play() 
    
    # 退回最稳定的 UDP 监听模式
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 9999))
    sock.setblocking(False) 
    
    stage = omni.usd.get_context().get_stage()
    
    shared_mat_path = "/World/HighFrictionMaterial"
    if not stage.GetPrimAtPath(shared_mat_path).IsValid():
        shared_material = PhysicsMaterial(
            prim_path=shared_mat_path, static_friction=1.5, dynamic_friction=1.0, restitution=0.0       
        )
    else:
        shared_material = PhysicsMaterial(prim_path=shared_mat_path)
        
    print("✅ 3D 渲染引擎就绪，采用【极简 UDP 通讯 + 全局高摩擦 + 无限旋转惯量】防崩溃架构！")
    
    while simulation_app.is_running():
        world.step(render=True)
        
        try:
            # 🌟 核心：捕获发送方的地址 (addr)，稍后要用到
            data, addr = sock.recvfrom(65536)
            payload = json.loads(data.decode('utf-8'))
            
            if payload.get("cmd") == "BATCH_SPAWN":
                st = payload["station"]
                batch_id = payload["batch_id"] 
                l, w, h = payload["length"], payload["width"], payload["height"]
                wx = payload.get("center_x", 0.0)
                wy = payload.get("center_y", 0.0)
                
                parent_path = f"/group_{batch_id}"
                if not stage.GetPrimAtPath(parent_path).IsValid():
                    UsdGeom.Xform.Define(stage, parent_path)
                
                cleared_count = 0
                kept_count = 0
                
                for prim in stage.Traverse():
                    name = prim.GetName()
                    if name.startswith("box_") and f"_{st}_" in name:
                        path = prim.GetPath().pathString
                        try:
                            xf = XFormPrim(prim_path=path)
                            pos, _ = xf.get_world_pose()
                            current_x, current_y = pos[0], pos[1]
                            dist = math.hypot(current_x - wx, current_y - wy)
                            
                            if dist < 1.5:  
                                rx = random.uniform(-100, 100)
                                ry = random.uniform(-100, 100)
                                rz = random.uniform(-500, -200)
                                xf.set_world_pose(position=np.array([rx, ry, rz]))
                                if prim.HasAttribute("visibility"):
                                    prim.GetAttribute("visibility").Set("invisible")
                                cleared_count += 1
                            else:
                                kept_count += 1
                        except:
                            pass
                
                if cleared_count > 0 or kept_count > 0:
                    print(f"🧹 智能清场完毕：隐身坠入深渊 {cleared_count} 个，保留终点 {kept_count} 个！")

                print(f"📦 瞬间召唤新订单，挂载至 {parent_path}！共 {len(payload['boxes'])} 个箱子...")
                
                for i, box in enumerate(payload["boxes"]):
                    name = f"box_{batch_id}_{st}_{i}" 
                    path = f"{parent_path}/{name}"
                    px, py, pz = box["pos"]
                    
                    cuboid = DynamicCuboid(
                        prim_path=path, name=name,
                        position=np.array([px, py, pz + 0.02]), orientation=np.array(box["quat"]), 
                        scale=np.array([l, w, h]), color=np.array([0.8, 0.6, 0.4]), mass=2.0 
                    )
                    
                    cuboid.apply_physics_material(shared_material)
                    mass_api = UsdPhysics.MassAPI.Get(stage, path)
                    if not mass_api:
                        mass_api = UsdPhysics.MassAPI.Apply(stage.GetPrimAtPath(path))
                    mass_api.CreateDiagonalInertiaAttr().Set(Gf.Vec3f(1e8, 1e8, 1e8))
                
                print(f"✅ 订单 {batch_id} 的 {st} 整垛瞬间生成完毕！")
                
                # 🌟🌟🌟 极其关键：箱子生成完后，向代理节点发送确认回执！
                sock.sendto(b"ACK", addr)
                
        except (BlockingIOError, json.JSONDecodeError): 
            pass
        except Exception as e:
            print(f"❌ 警告: 捕获到异常 {e}")
                
    simulation_app.close()

if __name__ == '__main__':
    main()