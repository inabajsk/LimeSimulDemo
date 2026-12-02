#!/usr/bin/env python3
"""Trajectory logger for LimeSimulDemo.

Records, with wall-clock timestamps (seconds since this logger started):
  - plans : Nav2 global plans published on /plan (the planned path)
  - truth : Gazebo ground truth of the robot and the coke can (gz model -p)
  - odom  : /odom (wheel odometry, ~5 Hz)
  - amcl  : /amcl_pose (AMCL estimate)
  - events: behavior-tree log lines ("start ...", "Going to ...") from cm.log

Usage (inside the container, before running a tree such as bt_pp_north):
  source /usr/share/gazebo/setup.sh   # needed for the gz command
  python3 /root/bin/traj.py [OUT.json] [CM_LOG]
The JSON file is rewritten every 2 seconds; stop with Ctrl-C after the run.
Draw it with:  python3 /root/bin/trajplot.py OUT.json
"""
import json
import os
import re
import subprocess
import sys
import threading
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from nav_msgs.msg import Path, Odometry
from geometry_msgs.msg import PoseWithCovarianceStamped

OUT = sys.argv[1] if len(sys.argv) > 1 else '/root/traj.json'
CM_LOG = sys.argv[2] if len(sys.argv) > 2 else '/root/cm.log'
ROBOT = 'turtlebot3_lime_system'
CAN = 'coke1'
T0 = time.time()


def now():
    return round(time.time() - T0, 2)


class TrajLogger(Node):
    def __init__(self):
        super().__init__('traj_logger')
        self.plans, self.truth, self.odom, self.amcl, self.events = [], [], [], [], []
        self.lock = threading.Lock()
        self.can = []
        self.create_subscription(Path, '/plan', self.on_plan, 10)
        self.create_subscription(Odometry, '/odom', self.on_odom, 10)
        latched = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(PoseWithCovarianceStamped, '/amcl_pose', self.on_amcl, latched)
        threading.Thread(target=self.truth_loop, daemon=True).start()
        threading.Thread(target=self.log_loop, daemon=True).start()
        self.create_timer(2.0, self.dump)

    def on_plan(self, m):
        pts = [(round(p.pose.position.x, 3), round(p.pose.position.y, 3)) for p in m.poses[::3]]
        if m.poses:
            last = m.poses[-1].pose.position
            pts.append((round(last.x, 3), round(last.y, 3)))
        with self.lock:
            self.plans.append({'t': now(), 'pts': pts})

    def on_odom(self, m):
        t = now()
        if self.odom and t - self.odom[-1][0] < 0.2:
            return
        p = m.pose.pose.position
        with self.lock:
            self.odom.append((t, round(p.x, 3), round(p.y, 3)))

    def on_amcl(self, m):
        p = m.pose.pose.position
        with self.lock:
            self.amcl.append((now(), round(p.x, 3), round(p.y, 3)))

    @staticmethod
    def gz_pose(name):
        out = subprocess.run(['gz', 'model', '-m', name, '-p'], capture_output=True, text=True, timeout=5).stdout.split()
        return [float(v) for v in out[:6]] if len(out) >= 6 else None

    def truth_loop(self):
        k = 0
        while True:
            try:
                r = self.gz_pose(ROBOT)
                if k % 4 == 0:                 # the can moves rarely; read it less often
                    self.can = self.gz_pose(CAN) or []
                if r:
                    rec = [now(), r[0], r[1], r[5]] + (self.can[:3] if self.can else [])
                    with self.lock:
                        self.truth.append(rec)   # [t, x, y, yaw, can_x, can_y, can_z]
            except Exception:
                pass
            k += 1
            time.sleep(0.1)

    def log_loop(self):
        while not os.path.exists(CM_LOG):
            time.sleep(1)
        f = open(CM_LOG, errors='ignore')
        f.seek(0, 2)                           # only lines written after the logger started
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.1)
                continue
            if re.search(r'\[ INFO\] \S+\s+: (start|Going to)', line) or 'mission' in line:
                with self.lock:
                    self.events.append((now(), line.strip()[:160]))

    def dump(self):
        with self.lock:
            d = {'plans': self.plans, 'truth': self.truth, 'odom': self.odom,
                 'amcl': self.amcl, 'events': self.events}
        json.dump(d, open(OUT + '.tmp', 'w'))
        os.replace(OUT + '.tmp', OUT)


def main():
    rclpy.init()
    rclpy.spin(TrajLogger())


if __name__ == '__main__':
    main()
