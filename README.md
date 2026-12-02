# Turtlebot3 Lime application sample with Behavior Tree and ros_actor
This repository contains demo code for Lime, the next generation TurtleBot3 with a Jetson GPU and a 6-DOF manipulator, running in a single PC environment using Docker.

> **About this fork**
> This is a fork of [momoiorg-repository/LimeSimulDemo](https://github.com/momoiorg-repository/LimeSimulDemo) (the original, "upstream" repository).
> In addition to the original demo, it contains:
> - fixes that keep the robot from tipping over while grasping and carrying a can,
> - a light coke can model for grasping (`project/resource/models/coke_can_light`),
> - a pick-and-place demo that carries the can to a specified place (`bt_pp_west` / `bt_pp_north` / `bt_pp_east`),
> - tools that record and plot the planned and actual robot paths (`bin/traj.py`, `bin/trajplot.py`).

## Getting the code

### Just use the demo
Clone this repository (note: use `git clone` for the first download; `git pull` is only for updating a folder you have already cloned).
```
$ git clone https://github.com/inabajsk/LimeSimulDemo.git
$ cd LimeSimulDemo
```
To get later updates, run `git pull` inside the `LimeSimulDemo` folder.

### Make your own changes (fork workflow)
You cannot push to someone else's repository, so make your own copy on GitHub first.
1. Open https://github.com/inabajsk/LimeSimulDemo (or the original repository) and press **Fork** at the top right to copy it to your GitHub account.
2. Clone **your fork** and register the original repository as `upstream`:
   ```
   $ git clone git@github.com:<your-account>/LimeSimulDemo.git      # or https://github.com/<your-account>/LimeSimulDemo.git
   $ cd LimeSimulDemo
   $ git remote add upstream https://github.com/momoiorg-repository/LimeSimulDemo.git
   $ git remote -v        # origin = your fork, upstream = original
   ```
3. Work on a branch, commit, and push to your fork:
   ```
   $ git switch -c my-change
   $ git add -A
   $ git commit -m "describe what you changed"
   $ git push -u origin my-change
   ```
   Open a Pull Request on GitHub if you want to propose the change to the original authors.
4. Take in updates of the original repository:
   ```
   $ git switch main
   $ git pull upstream main
   $ git push origin main
   ```

## Installation
- Make sure the DISPLAY environment variable is set properly

Misconfiguration of X windows can be a source of trouble.  By default, it is set to use WSL, and if you can use X windows from the WSL environment, it should work as is.
For Linux, the X server must be configured to accept access via tcpip (e.g. xhost +).  
Value of the DISPLAY environment variable should be:  
'IP address of host os':0.0  

```
$ printenv DISPLAY # for checking DISPLAY environment variable
$ cd LimeSimulDemo # the folder you cloned above
$ docker compose build
$ docker compose up
```

`docker compose build` copies `project/` (robot model, world, can model) and `bin/` into the image.
If you change files under `project/resource/` (for example `turtlebot3_lime.urdf.xacro`), run `docker compose build` again.
`pytwb_ws/` and `bin/` are mounted into the container, so changes there are visible without rebuilding.

By these operations, docker will now start and an X window will appear. From now on, we will work within this window.  The first thing you need to do is register the package you'll be running here. The package sources are in ~/pytwb_ws, and the following operations register the 'cm1' package there, which contains various sample codes you can run.
```
# cd ~/pytwb_ws
# pytwb
> create cm1
Y
```

The installation is now complete.

## Demo Code Execution


https://github.com/user-attachments/assets/d8400567-b3ed-41d0-9b63-0da5fb4651f3


- Launching the simulation environment

```
# run_all
```

You will now see one Gazebo screen and two Rviz screens.
In the navigation Rviz, set the initial pose of the robot with "2D Pose Estimate" (near the origin, facing right) if localization has not converged.

As a next step, run sample codes which are in Behavior Tree or ros_actor actor format. They can be executed from the command interpreter provided by ros_actor. The source code for these is located under ~/pytwb_ws/src/cm1.

- Launch vscode, attach to 'limesimuldemo' docker from Remote Explorer, and open the /root/pytwb_ws directory.

- When you run '~/pytwb_ws/src/cm1/\_\_main\_\_.py from vscode, a command prompt will appear.
  (Alternatively, run `cd ~/pytwb_ws/src/cm1; python3 __main__.py` in another terminal of the container.)

- From the command prompt, type 'bt_search' to start the demo.  The operation executes the 'bt_search' Behavior Tree.

To run the demo, you need to add Coke Can
from Gazebo's Insert tab.  Any Coke Can position should work.

##  Grasping Coke Can
You can also try to get a robot to grasp Coke Cans by running 'bt_catch' Behavior Tree.
The original Coke Can model (0.39 kg) is too heavy to pick, so use the light can model included in this repository
(`project/resource/models/coke_can_light`: 0.039 kg with matching inertia and a simple cylinder collision).

1. Insert the normal "Coke Can" once from Gazebo's Insert tab (this downloads its mesh to `~/.gazebo/models/coke_can`, which the light model reuses), then delete it.
2. Install the light model and place it, for example 2.6 m in front of the start position:
   ```
   # mkdir -p ~/.gazebo/models
   # cp -r /project/resource/models/coke_can_light ~/.gazebo/models/
   # ros2 run gazebo_ros spawn_entity.py -entity coke1 -file ~/.gazebo/models/coke_can_light/model.sdf -x 2.6 -y -0.3 -z 0.0
   ```
   After copying, "Coke Can (light, 0.039 kg)" also appears in Gazebo's Insert tab.

Do not just change the Mass of the normal can in Gazebo's model editor: the inertia stays the value for 0.39 kg, the contact simulation becomes unstable and the robot can be flung or tipped over.

- Place the light Coke Can in a position directly visible to the robot and start 'bt_catch'.

## Picking Operation
The picking operation, which combines bt_search and bt_catch, can be executed by the 'bt_pick' Behavior Tree.
The arm is folded (ArmHome) before driving, and after grasping the can is lifted slowly in front of the robot (ArmCarry) so that the robot does not tip over.

## Pick and Place
`bt_pp_west`, `bt_pp_north` and `bt_pp_east` find the can, grasp it, carry it to another room and put it on the floor.
```
$ bt_pp_west     # west room  (-0.5, -0.5, 3.14)
$ bt_pp_north    # north room (1.0, 3.0, 1.57)
$ bt_pp_east     # east room  (4.5, 0.5, 0.0)
```
Each tree is `bt_search` → `bt_catch` → `SetBlackboard` (destination) → `bt_place`.
`bt_place` drives to the destination (GoToPose), lowers the can and opens the gripper (PutDown), backs off about 12 cm and folds the arm.

The destination is the pose `(x [m], y [m], theta [rad])` in the map frame where the robot stops; the can is put about 0.33 m in front of it.
To add your own destination, copy a tree and change its ID and the `value`, then restart `__main__.py` (trees are loaded at start-up):
```xml
<!-- pytwb_ws/src/cm1/cm1/trees/bt_pp_kitchen.xml -->
<BehaviorTree ID="bt_pp_kitchen">
<Sequence name="main">
    <bt_search name="global_search"/>
    <bt_catch name="pick_action"/>
    <SetBlackboard name="set_destination" key="target_pose" value="[(3.5, 3.5, 1.57)]" />
    <bt_place name="place_action"/>
</Sequence>
</BehaviorTree>
```
Map coordinates can be read by clicking the map with "Publish Point" in Rviz while running `ros2 topic echo /clicked_point`.

The grasp is held by the gazebo_grasp_fix plugin; its `release_tolerance` in `project/resource/turtlebot3_lime.urdf.xacro` is set to 0.003 so that the can is neither dropped while carried nor stuck to the hand after opening (rebuild the image after changing it).

## Recording planned and actual paths
`bin/traj.py` records the Nav2 global plans (`/plan`), the Gazebo ground truth of the robot and the can, `/odom`, `/amcl_pose` and the behavior-tree log into a JSON file.
`bin/trajplot.py` draws the planned and actual paths on the map (approach phase and carry phase).
```
# source /usr/share/gazebo/setup.sh
# python3 /root/bin/traj.py /root/traj.json      # start before running a tree, Ctrl-C after it finishes
# python3 /root/bin/trajplot.py /root/traj.json  # -> /root/traj.png
```
The behavior-tree events are read from the command interpreter's output file given as the second argument (default `/root/cm.log`, e.g. when started as `python3 -u __main__.py > /root/cm.log`).
If there is no such file (for example when `__main__.py` is run from vscode), only the events are missing; plans and paths are still recorded.

## Internal structure
ros_actor is heavily used to implement each Behavior Tree. As the main thing,
- Nav2 operation,
- MoveIt2 operation,
- Analysis of camera information,

etc.

[Detailed description](doc/app.pdf)

## ros_actor mechanism documentation
- [Principle of ros_actor](doc/principle.pdf)

## Related repositories and sites
- [LimeSimulDemo (original)](https://github.com/momoiorg-repository/LimeSimulDemo)
- [ros_actor](https://github.com/momoiorg-repository/ros_actor)
- [pytwb](https://github.com/momoiorg-repository/pytwb)
- [vector_map](https://github.com/RobotSpatialCognition/vector)

## Dependencies  
Special thanks to the following works:  
- [“turtlebot3_behavior_demos”](https://github.com/sea-bass/turtlebot3_behavior_demos) by sea-bass  
Gazebo world is derived from this repository.
- [lecture page of OpenCV and Python](https://demura.net/education/22777.html) by Demura Kosei  

## About us
[momoi.org](https://momoi.org/?yada_wiki=ros-related-projects)
