# Python script for Blender to pick up the 'Cube' object and move it into the circle on the base


import sys

#Replace system_python_path with the path to the Python PIL library on your PC
#Note the 'r' before the quotation marks; it helps avoid issues with special characters
percorso_python_sistema = r"C:\Users\Ciccio\AppData\Local\Programs\Python\Python313\Lib\site-packages"

if percorso_python_sistema not in sys.path:
    sys.path.append(percorso_python_sistema)

# You can now import Pillow without errors


import cv2  # For camera management
import time 
import os

import bpy
from mathutils import Matrix
import math


from PIL import Image
import matplotlib.pyplot as plt
import numpy as np



# physical parameters of the TinkerKit arm
d1 = 0.075 # Base bone height  (75 mm)
a2 = 0.125 # bone arm length (125 mm)
a3 = 0.125 # Forearm bone length (125 mm)
a4 = 0.185 # length of the Wrist Vertical bone + length of the gripper (185 mm)

# Dimensions of the Cube object: Dimensions: (dx = 58 mm, dy = 28 mm, dz = 72 mm)
dx = 0.075  
dy = 0.025
dz = 0.085

pez = dz/2 - d1     # height of the center of the Cube object - the height of the Base bone
phi = -3.1415/3     # The angle between the 'Wrist_vertical' bone and the horizontal −3.1415/3 radians is equivalent to −60°

# caliper corners
gripopen =  0.6981 # grip-open angle: 0.6981 radians, which is equivalent to 40°  
gripeng = 0.1745   # Gripping angle of the engage (grip angle): 0.1745 radians, which is equivalent to 14°
gripclose = 0.0    # Closed-gripper angle (griclose): 0.0 radians, which is equivalent to 0°

# rotation angles of the bones in the arm's rest position
theta1 = 0.0        # angle of the bone Base (y_R)
theta2 = 2.3561     # angle of the bone Arm (x_R), 2.3561 corresponds to 135°
theta3 = 0.0        # angle of the bone Forearm (x_R) relative to the bone axis Arm
theta4 = 0.0        # angle of the bone Wrist_vertical (x_R) relative to the bone axis Forearm
theta5 = 0.0        # angle of the bone Wrist_rotation (y_R)
theta6 = gripclose  # angle of the bone Gripper (z_R) for opening and closing the gripper



def angoliPresaRilascioCube(x, y, z):
    # are determined the angles theta1, theta2, theta3, tetha4 of the bones for grabbing the Cube object

    # Determination of theta1, rotation angle of the 'Base' bone to reach the 'Cube' object to be picked up
    # math.atan2() it is the arctangent function with quadrant handling
    theta1 = math.atan2(y, x)  # in radians
    
    # Calculation of angles theta2, theta3 and theta4 for bone rotation Arm, Forearm e Wrist_vertical, calling phi the angle between the gripper (or the Wrist_vertical bone) and the horizontal. The formulas are taken from the text RoboGame Vol. 4, p. 176.
   
    pek = pow( x**2 + y**2, 1/2)       #distance from the origin to the center of the Cube object
    
    # Calculate the position (pwk, pwz) of the base of the Wrist_vertical bone in the vertical plane containing it, where the k-axis is in the horizontal plane X, Y  
    pwk = pek - a4*math.cos(phi)
    pwz = pez - a4*math.sin(phi)
    
    # Calculation of angle theta3 (between the Forearm bone and the axis of the Arm bone)
    cos_theta3 = (pwk**2 + pwz**2 -a3**2 - a2**2)/(2*a3*a2)     #  cos_theta3 is equal to math.cos(theta3)
    sin_theta3 = - pow( 1 - cos_theta3**2, 1/2)                        # sin_theta3 is equal to math.sin(theta3)
    theta3 = math.atan2(sin_theta3, cos_theta3)
    
    # Calculation of the angle theta2 that the 'Arm' bone forms with the horizontal X, Y plane
    cos_theta2 = (pwk*(a2+a3*cos_theta3) + pwz*a3*sin_theta3)/((a2 + a3*cos_theta3)**2 + (a3*sin_theta3)**2)    #  cos_theta2 is equal to a math.cos(theta2)

    sin_theta2 = (pwz*(a2+a3*cos_theta3) - pwk*a3*sin_theta3)/((a2 + a3*cos_theta3)**2 + (a3*sin_theta3)**2)    # sin_theta2 is equal to math.sin(theta2)
    
    theta2 = math.atan2(sin_theta2, cos_theta2)
    
    # Calculation of the angle theta 4 that the 'Wrist Vertical' bone forms with the axis of the 'Forearm' bone
    theta4 = phi - theta2 - theta3

    return (theta1, theta2, theta3, theta4)



def presaCube(theta1, theta2, theta3, theta4):
    
    '''
    Location of the item to be picked up: Cube, Location: (x (mm), y (mm), z (mm)) 
    
    Calculation of angles theta1, theta2, theta3, and theta4 for arm rotation and gripping

    Sequence of actions for grasping the Cube object:
    
    frames: 1   → 30:  Gripper opening: (x_R: 0° —> gripopen)
    frames: 30  → 60:  Wrist flexion Wrist_vertical: (z_R: 0° —> 45°)  
    frames: 60  → 90:  Base bone rotation: (y_R: 0° —> theta1)
    frames: 90  → 120: Wrist rotation Wrist_vertical: (z_R: 45° —> theta4 + 90°)
    frames: 120 → 150: Forearm rotation: (z_R: 0° —> theta3 + 90°)
    frames: 150 → 180: Arm rotation: (z_R: 135° → theta2)
    frames: 180 → 210: Gripper closure for grasping: (x_R: gripopen —> gripeng)
    '''
    
    
    # Armature object selection
    armature_name = "Armature"  # armature item name
    armature = bpy.data.objects[armature_name]
    bpy.context.view_layer.objects.active = armature

    # Switching to mode 'POSE'
    bpy.ops.object.mode_set(mode='POSE')

    
    # Open gripper angle: gripopen ; engage gripper angle: gripeng 
    # Gripper opening: (x_R: gripclose —> gripopen , frames: 1 —> 30), (x_R = gripopen, frames: 30 —> 180), (x_R:  gripopen —> gripeng, frames: 180 —> 210);

    # Reference to the bone to be animated
    bone_name = "Gripper"          # bone to be animated
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'
    
    # Set rotation at frame 1 
    pose_bone.rotation_euler = ( 0.0, 0.0, -gripclose)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation at frame 30 
    pose_bone.rotation_euler = ( 0.0 , 0.0, -gripopen)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=30)

    # Continuously adjust the gripper opening up to the frame 180 
    pose_bone.rotation_euler = ( 0.0, 0.0, -gripopen)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=180)

    # Gripper closure for grasping: (x_R: gripopen —> gripeng, frames: 180 —> 210)
    pose_bone.rotation_euler = ( 0.0 , 0.0, -gripeng)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=210)



    
    #Using the Blender interface to control servomotors via the PC's serial port
    # We create the frames for the Cubo_Dati_Gripper

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Gripper to be animated
    object_name = "Cubo_Dati_Gripper"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set rotation at frame 1 
    obj.rotation_euler = ( 0.0, 0.0, gripclose)  
    obj.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation at frame 30 
    obj.rotation_euler = ( 0.0, 0.0, gripopen)  
    obj.keyframe_insert(data_path="rotation_euler", frame=30)

    # Continuously adjust the gripper opening up to the frame 180 
    obj.rotation_euler = ( 0.0, 0.0, gripopen)  
    obj.keyframe_insert(data_path="rotation_euler", frame=180)

    #Gripper closure for grasping: (x_R: gripopen —> gripeng, frames: 180 —> 210)
    obj.rotation_euler = ( 0.0, 0.0, gripeng)  
    obj.keyframe_insert(data_path="rotation_euler", frame=210)

    


    # Wrist flexion Wrist_vertical: (z_R = 0°, frames: 1 → 30), (z_R: 0° → 45°, frames: 30 → 60), (z_R = 45° , frames: 60 → 90 ), (z_R: 45° → theta4 + 90°, frames: 90 → 120 )

    # Reference to the bone to be animated
    bone_name = "Wrist_vertical" 
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'  

    # Set rotation to frame 1 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 30 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=30)

    # Set rotation to frame 60 
    pose_bone.rotation_euler = (0.7854, 0.0, 0.0 )  # 0.7854 in radians, it is equivalent to 45°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=60)
    
     # Set rotation to frame 90 
    pose_bone.rotation_euler = (0.7854, 0.0, 0.0 )  # 0.7854 in radians, it is equivalent to 45°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=90)

     # Set rotation to frame 120 
    pose_bone.rotation_euler = (theta4 + 1.5708, 0.0, 0.0 )  # 1.5708 in radians, it is equivalent to 90°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=120)

     # Set rotation to frame 210 
    pose_bone.rotation_euler = (theta4 + 1.5708, 0.0, 0.0 )  # 1.5708 in radians, it is equivalent to 90°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=210)



    
    #Using the Blender interface to control servomotors via the PC's serial port 
    # we create the frames for the Cubo_Dati_Wrist_Vertical

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Wrist_Vertical object to be animated
    object_name = "Cubo_Dati_Wrist_Vertical"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set rotation to frame 1 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 30 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=30)

    # Set rotation to frame 60 
    obj.rotation_euler = (0.7854, 0.0, 0.0)  # 0.7854 in radians, it is equivalent to 45°
    obj.keyframe_insert(data_path="rotation_euler", frame=60)
    
    # Set rotation to frame 90 
    obj.rotation_euler = (0.7854, 0.0, 0.0)  # 0.7854 in radians, it is equivalent to 45°
    obj.keyframe_insert(data_path="rotation_euler", frame=90)

    # Set rotation to frame 120 
    obj.rotation_euler = (theta4 + 1.5708, 0.0, 0.0)  # 1.5708 in radians, it is equivalent to 90°
    obj.keyframe_insert(data_path="rotation_euler", frame=120)

    # Set rotation to frame 210 
    obj.rotation_euler = (theta4 + 1.5708, 0.0, 0.0)  # 1.5708 in radians, it is equivalent to 90°
    obj.keyframe_insert(data_path="rotation_euler", frame=210)

    


   
    # Rotation of the bone Base: (y_R = 0° , frames: 0 → 60), (y_R = 0° → theta1 , frames: 60 → 90)

    # Reference to the bone to be animated
    bone_name = "Base"          # bone to be animated
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'  

    # Set rotation to frame 1 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 60 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=60)

    # Set rotation to frame 90
    pose_bone.rotation_euler = (0.0, theta1, 0.0) # theta1 calculated in radians based on the object's position Cube
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=90)

    # Set rotation to frame 210
    pose_bone.rotation_euler = (0.0, theta1, 0.0) # theta1 calculated in radians based on the object's position Cube
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=210)

    # Set rotation to frame 240
    pose_bone.rotation_euler = (0.0, theta1, 0.0) # theta1 calculated in radians based on the object's position Cube
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=240)


    
    #To control the servomotors by interfacing Blender with the PC's serial port, we use the "Blendixserial" add-on; unfortunately, this add-on does not allow for the selection of individual bones. Consequently, we have created "data" cubes that rotate in sync with their corresponding bones. This allows us to read the angles—theta1, theta2, theta3, and theta4—of the rotating bones (Base, Arm, Forearm, and Wrist_vertical) frame by frame. We then create the frames for the "Base_Data_Cube" (Cubo_Dati_Base).

    
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to Cubo_Dati_Base to be animated
    object_name = "Cubo_Dati_Base"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set rotation to frame 1 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 60 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=60)

    # Set rotation to frame 90
    obj.rotation_euler = (0.0, theta1, 0.0) # theta1 calculated in radians based on the object's position Cube
    obj.keyframe_insert(data_path="rotation_euler", frame=90)

    # Set rotation to frame 210
    obj.rotation_euler = (0.0, theta1, 0.0) # theta1 calculated in radians based on the object's position Cube
    obj.keyframe_insert(data_path="rotation_euler", frame=210)

    # Set rotation to frame 240
    obj.rotation_euler = (0.0, theta1, 0.0) # theta1 calculated in radians based on the object's position Cube
    obj.keyframe_insert(data_path="rotation_euler", frame=240)

    


# Forearm rotation: (z_R = 0°, frames: 1 → 120), (z_R: 0° → theta3 + 90°, frames: 120 → 150)

    # Reference to the bone to be animated
    bone_name = "Forearm"         
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'  

    # Set rotation to frame 1 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 120 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=120)

    # Set rotation to frame 150 
    pose_bone.rotation_euler = (theta3 + 1.5708, 0.0, 0.0 )  # 1.5708 in radians, it is equivalent to 90°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=150)

    # Set rotation to frame 210 
    pose_bone.rotation_euler = (theta3 + 1.5708, 0.0, 0.0 )  # 1.5708 in radians, it is equivalent to 90°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=210)


    
    #To control the servomotors from the Blender interface via the PC's serial port, we create the frames for the Cubo_Dati_Forearm.
    
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to Cubo_Dati_Base to be animated
    object_name = "Cubo_Dati_Forearm"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set rotation to frame 1 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 120 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=120)

    # Set rotation to frame 150 
    obj.rotation_euler = (theta3 + 1.5708, 0.0, 0.0 )  # 1.5708 in radians, it is equivalent to 90°
    obj.keyframe_insert(data_path="rotation_euler", frame=150)

    # Set rotation to frame 210 
    obj.rotation_euler = (theta3 + 1.5708, 0.0, 0.0)  # 1.5708 in radians, it is equivalent to 90°
    obj.keyframe_insert(data_path="rotation_euler", frame=210)

    



    # Arm rotation: (z_R = 135°, frames: 1 → 150), ( z_R = 145° → theta2, frames: 150 → 180)

    # Reference to the bone to be animated
    bone_name = "Arm"         
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'  

    # Set rotation to frame 1 
    pose_bone.rotation_euler = (2.3561, 0.0, 0.0 )  # 2.3561 in radians, equivalent to 135°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 150 
    pose_bone.rotation_euler = (2.3561, 0.0, 0.0 )  # 2.3561 in radians, equivalent to 145°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=150)

    # Set rotation to frame 180 
    pose_bone.rotation_euler = (theta2, 0.0, 0.0 )  # 
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=180)

    # Set rotation to frame 210 
    pose_bone.rotation_euler = (theta2, 0.0, 0.0 )  # 
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=210)
  
  
    # Torna in modalità oggetto
    bpy.ops.object.mode_set(mode='OBJECT')


    '''
    # To control the servomotors by interfacing Blender with the PC's serial port, we use the add-on 
    Blendixserial unfortunately, this add-on does not allow for the selection of individual bones. Consequently, we have created "data" cubes "dati" 
    that rotate in sync with their corresponding bones. This allows us to read the angles
    theta1, theta2, theta3, theta4 of the rotating bones (Base, Arm, Forearm, Wrist_vertical, Gripper). 

    '''

    # Let's create the frames for the Cubo_Dati_Arm
    # Rotation of Cubo_Dati_Arm: (z_R = 135°, frames: 1 → 150), ( z_R = 135° → theta2, frames: 150 → 180)    
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Arm to be animated
    object_name = "Cubo_Dati_Arm"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = (2.3561, 0.0, 0.0 ) # 2.3561 in radians, equivalent to 145°

    # Inserts the keyframe for rotation in the frame=1
    obj.keyframe_insert(data_path="rotation_euler", frame=1)

    # Set rotation to frame 150 
    obj.rotation_euler = (2.3561, 0.0, 0.0)  # 2.3561 in radianti equivalente a 145°
    obj.keyframe_insert(data_path="rotation_euler", frame=150)

    # Set rotation to frame 180 
    obj.rotation_euler = (theta2, 0.0, 0.0)  # 
    obj.keyframe_insert(data_path="rotation_euler", frame=180)

    # Set rotation to frame 210 
    obj.rotation_euler = (theta2, 0.0, 0.0)  # 
    obj.keyframe_insert(data_path="rotation_euler", frame=210)

    


    '''
    End of the actions for grabbing the object!
    '''



def trasportoCube(theta1, theta2, theta3, theta4):

    '''
    Sequenza di azioni per il trasporto dell'oggetto:
    
    Arm rotation:  (z_R : theta2_old —> 135° , frames: 210 —> 240)
    Forearm rotation: (z_R: theta3_old + 90° —> 0° , frames: 210 —> 240)
    Wrist_vertical rotation: (z_R: theta4_old + 90° → 45°, frames: 210 → 240)
    Base rotation:  (y_R: theta1_old —> theta1, frames: 240 —> 270) 
    Arm rotation:  (z_R : 135° —> theta2, frames: 270 —> 300)
    Forearm rotation: (z_R: 0° —> theta3 + 90° , frames: 270 —> 300)
    Wrist_vertical rotation: (z_R: 45° → theta4 + 90° , frames: 270 → 300)
    Gripper opening: (x_R : gripeng —> gripopen, frames: 300 —> 330)

    '''

    # Select the armature object
    armature_name = "Armature"  # armature object name
    armature = bpy.data.objects[armature_name]
    bpy.context.view_layer.objects.active = armature

    # Make sure you are in mode 'POSE'
    bpy.ops.object.mode_set(mode='POSE')

    
    # Arm rotation:  (z_R = theta2 , frames: 180 —> 210), (z_R : theta2 —> 135° , frames: 210 —> 240), (z_R : 135° —> theta2 , frames: 270 —> 300)

    # Reference to the bone to be animated
    bone_name = "Arm"
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'


    # Set rotation to frame 240 
    pose_bone.rotation_euler = (2.3561, 0.0, 0.0 )  # 2.3561 in radians, equivalent to 135°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=240)

    # Set rotation to frame 270 
    pose_bone.rotation_euler = (2.3561, 0.0, 0.0)  # 2.3561 in radians, equivalent to 135°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=270)

    # Set rotation to frame 300 
    pose_bone.rotation_euler = (theta2, 0.0, 0.0 )  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=300)
    
     # Set rotation to 330 
    pose_bone.rotation_euler = (theta2, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=330)

    
    
    #To control the servomotors, we use the Blender interface connected to the PC's serial port. We then create the frames for the `Cubo_Dati_Arm`.       
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Arm to be animated
    object_name = "Cubo_Dati_Arm"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'
    
    # Set rotation to frame 240 
    obj.rotation_euler = (2.3561, 0.0, 0.0 )  # 2.3561 in radians, equivalent to135°
    obj.keyframe_insert(data_path="rotation_euler", frame=240)

    # Set rotation to frame 270 
    obj.rotation_euler = (2.3561, 0.0, 0.0 )  # 2.3561 in radians, equivalent to 135°
    obj.keyframe_insert(data_path="rotation_euler", frame=270)

    # Set rotation to frame 300 
    obj.rotation_euler = (theta2, 0.0, 0.0 )  
    obj.keyframe_insert(data_path="rotation_euler", frame=300)
    
     # Set rotation to frame 330 
    obj.rotation_euler = (theta2, 0.0, 0.0 )  
    obj.keyframe_insert(data_path="rotation_euler", frame=330)

    

    # Forearm rotation: (z_R: theta3 + 90° —> 0° , frames: 210 —> 240),  (z_R: 0° —> theta3 + 90° , frames: 270 —> 300)

    # Reference to the bone to be animated
    bone_name = "Forearm"         
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'  
    
    # Imposta rotazione al frame 240 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=240)
    
    # Set rotation to frame 270 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=270)
    
    # Set rotation to frame 300 
    pose_bone.rotation_euler = (theta3 + 3.1415/2, 0.0, 0.0 )  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=300)
    
    # Set rotation to frame 330 
    pose_bone.rotation_euler = (theta3 + 3.1415/2, 0.0, 0.0 )  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=330)


    
    #To control the servomotors by interfacing Blender with the PC's serial port, we create the frames for the Cubo_Dati_Forearm.
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Base to be animated
    object_name = "Cubo_Dati_Forearm"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set rotation to frame 240 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=240)
    
    # Set rotation to frame 270 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=270)
    
    # Set rotation to 300 
    obj.rotation_euler = (theta3 + 3.1415/2, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=300)
    
    # Set rotation to 330 
    obj.rotation_euler = (theta3 + 3.1415/2, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=330)

    

    # Wrist_vertical rotation: (z_R = theta4 + 90° → 45°, frames: 210 → 240), (z_R: 45° → theta4 + 90° , frames: 270 → 300)

    # Reference to the bone to be animated
    bone_name = "Wrist_vertical" 
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'  

    # Set rotation to frame 240 
    pose_bone.rotation_euler = (3.1415/4, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=240)

    # Set rotation to frame 270 
    pose_bone.rotation_euler = (3.1415/4, 0.0, 0.0 )  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=270)

    # Set rotation to frame 300 
    pose_bone.rotation_euler = (theta4 + 3.1415/2, 0.0, 0.0 )  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=300)

    # Set rotation to frame 330 
    pose_bone.rotation_euler = (theta4 + 3.1415/2, 0.0, 0.0 )  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=330)

    
    # Using the Blender interface to control servomotors via the PC's serial port
    # let's create the frames for the Cubo_Dati_Wrist_Vertical

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Wrist_Vertical to be animated
    object_name = "Cubo_Dati_Wrist_Vertical"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set rotation to frame 240 
    obj.rotation_euler = (3.1415/4, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=240)

    # Set rotation to frame 270 
    obj.rotation_euler = (3.1415/4, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=270)

    # Set rotation to frame 300 
    obj.rotation_euler = (theta4 + 3.1415/2, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=300)

    # Set rotation to frame 330 
    obj.rotation_euler = (theta4 + 3.1415/2, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=330)

    


    # Set bone Base rotation:  (y_R: theta1 —> 0°, frames: 240 —> 270)

    # Reference to the bone to be animated
    bone_name = "Base"
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'
    
    # Set rotation to frame 270 
    pose_bone.rotation_euler = (0.0, theta1, 0.0) 
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=270)

    # Set rotation to frame 330 
    pose_bone.rotation_euler = (0.0, theta1, 0.0) 
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=330)


    
    # Using the Blender interface to control servomotors via the PC's serial port
    # Let's create the frames for the Cubo_Dati_Base

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Base to be animated
    object_name = "Cubo_Dati_Base"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set rotation to frame 270 
    obj.rotation_euler = (0.0, theta1, 0.0) 
    obj.keyframe_insert(data_path="rotation_euler", frame=270)

    # Set rotation to frame 330 
    obj.rotation_euler = (0.0, theta1, 0.0) 
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=330)


    


    # Set Gripper open: (x_R : gripeng —> gripopen, frames: 300 —> 330 )
    # Reference to the bone to be animated
    bone_name = "Gripper" 
    pose_bone = armature.pose.bones[bone_name]
    pose_bone.rotation_mode = 'XYZ'

    # Set rotation to frame 300 
    pose_bone.rotation_euler = ( 0.0, 0.0, -gripeng)  # pinza in presa
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=300)

    # Set rotation to frame 330 
    pose_bone.rotation_euler = ( 0.0, 0.0, -gripopen)  # pinza aperta
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=330)
    
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')

   

    #Per comandare i servomotori l'interfaccia di blender con la porta seriale del PC 
    # Creiamo i frames per il Cubo_Dati_Gripper

    # Torna in modalità oggetto
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Gripper to be animated
    object_name = "Cubo_Dati_Gripper"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'

    # Set animation to frame 300 
    obj.rotation_euler = (0.0, 0.0, gripeng)  # pinza in presa
    obj.keyframe_insert(data_path="rotation_euler", frame=300)

    # Set animation frame 330 
    obj.rotation_euler = (0.0, 0.0, gripopen)  # pinza aperta
    obj.keyframe_insert(data_path="rotation_euler", frame=330)



    
    # Deadline for actions related to the transport of the object
    



def braccioaRiposo(theta1, theta2, theta3, theta4):


    '''
    Sequence of actions to return the arm to a resting position after releasing the object: 
    Rotaation of Arm:  (zR : theta2 —> 135° , frames: 330 —> 360)
    Rotation of Forearm: (zR : theta3 + 90° —> 0° , frames: 330 —> 360)
    Wrist_vertical  flexion in resting position: ( zR : theta4 + 90° → 0°, frames: 330 → 360)
    Gripper always open:  ( xR = gripopen, frames: 330 → 360)
    Gripper closed in rest position:  ( xR : gripopen → gripclose, frames: 360 → 390)
    Base rotation at rest: (yR = theta1 , frames: 330 —> 360), (yR : theta1 —> 0° , frames: 360 —> 390)

    '''


    # Select the armatur object
    armature_name = "Armature"  # armature object name
    armature = bpy.data.objects[armature_name]
    bpy.context.view_layer.objects.active = armature

    # Make sure you are in mode'POSE'
    bpy.ops.object.mode_set(mode='POSE')


    # Arm rtoation in resting position: (zR : theta2 —> 135° , frames: 330 —> 360)

    # Reference to the bone to be animated
    bone_name = "Arm" 
    pose_bone = armature.pose.bones[bone_name]

    # Set rotation to frame 360 
    pose_bone.rotation_mode = 'XYZ'  
    pose_bone.rotation_euler = (3*3.1415/4, 0.0, 0.0)  # 3/4 pigreco in radians is equivalent to 135°
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=360)

    
    #To control the servomotors, we use the Blender interface connected to the PC's serial port. We then create the frames for the `Cubo_Dati_Arm`.       
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Arm to be animated
    object_name = "Cubo_Dati_Arm"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
    
    # Set the rotation on all axes
    obj.rotation_mode = 'XYZ'
    
    # Set rotation to frame 360 
    obj.rotation_euler = (3*3.1415/4, 0.0, 0.0 )  # 3/4 pigreco in radians is equivalent to 135°
    obj.keyframe_insert(data_path="rotation_euler", frame=360)

    


    # Forearm rotation in rest position: (zR : theta3 —> 0° , frames: 330 —> 360)

    # Make sure we are in mode 'POSE'
    bpy.ops.object.mode_set(mode='POSE')

    # Reference to the bone to be animated
    bone_name = "Forearm" 
    pose_bone = armature.pose.bones[bone_name]

    # Set rotation to frame 360 
    pose_bone.rotation_mode = 'XYZ'  
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=360)

    
    # To control the servomotors by interfacing Blender with the PC's serial port, we create the frames for the Cubo_Dati_Forearm.
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Base to be animated
    object_name = "Cubo_Dati_Forearm"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
        
        
        
        
    # Set rotation to frame 360 
    obj.rotation_mode = 'XYZ'  
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=360)


    

    #Wrist_vertical flexion in resting position: (zR : theta4 + 90° → 0°, frames: 330 → 360)

    # Reference to the bone to be animated
    bone_name = "Wrist_vertical" 
    pose_bone = armature.pose.bones[bone_name]

    # Make sure we are in mode 'POSE'
    bpy.ops.object.mode_set(mode='POSE')

    # Set rotation to frame 360 
    pose_bone.rotation_mode = 'XYZ'  # you can also use 'QUATERNION'
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=360)

   
    # To control the servomotors by interfacing Blender with the PC's serial port, we create the frames for the Cubo_Dati_Wrist_Vertical.
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Wrist_Vertical to be animated
    object_name = "Cubo_Dati_Wrist_Vertical"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
        
    # Set the rotation mode 
    obj.rotation_mode = 'XYZ'  

    # Set rotation to frame 360 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=360)

    
    
    # Gripper closure at rest position: (xR = gripopen, frames: 330 → 360), ( xR : gripopen → gripclose, frames: 360 → 390)

    # Reference to the bone to be animated
    bone_name = "Gripper" 
    pose_bone = armature.pose.bones[bone_name]

    # Make sure we are in mode 'POSE'
    bpy.ops.object.mode_set(mode='POSE')

    # Set rotation to frame 360 
    pose_bone.rotation_mode = 'XYZ'  
    pose_bone.rotation_euler = (0.0, 0.0, -gripopen)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=360)

    # Set rotation to frame 390 
    pose_bone.rotation_mode = 'XYZ' 
    pose_bone.rotation_euler = (0.0, 0.0, -gripclose)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=390)


    

    # To control the servomotors by interfacing Blender with the PC's serial port, we create the frames for the Cubo_Dati_Gripper 
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Gripper to be animated
    object_name = "Cubo_Dati_Gripper"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
        
    # Set the rotation mode 
    obj.rotation_mode = 'XYZ'  

    # Set rotation to frame 360 
    obj.rotation_euler = ( 0.0, 0.0, gripopen)  
    obj.keyframe_insert(data_path="rotation_euler", frame=360)

    # Set rotation to frame 390 
    obj.rotation_euler = (0.0, 0.0, gripclose)  
    obj.keyframe_insert(data_path="rotation_euler", frame=390)

    

    # Base rotation to rest position: (yR = theta1 , frames: 330 —> 360), (yR : theta1 —> 0° , frames: 360 —> 390)
    
    # Reference to the bone to be animated
    bone_name = "Base" 
    pose_bone = armature.pose.bones[bone_name]

    # Make sure we are in mode 'POSE'
    bpy.ops.object.mode_set(mode='POSE')

    # Set rotation to frame 360 
    pose_bone.rotation_mode = 'XYZ'  
    pose_bone.rotation_euler = (0.0, theta1, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=360)

    # Set rotation to frame 390 
    pose_bone.rotation_mode = 'XYZ' 
    pose_bone.rotation_euler = (0.0, 0.0, 0.0)  
    pose_bone.keyframe_insert(data_path="rotation_euler", frame=390)

    
    # To control the servomotors by interfacing Blender with the PC's serial port, we create the frames for the Cubo_Dati_Base.
    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')
  
    # Reference to the Cubo_Dati_Base to be animated
    object_name = "Cubo_Dati_Base"         
    
    # Retrieve the object by its name
    obj = bpy.data.objects.get(object_name)   
        
    # Set the rotation mode
    obj.rotation_mode = 'XYZ'  

    # Set rotation to frame 360 
    obj.rotation_euler = (0.0, theta1, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=360)

    # Set rotation to frame 390 
    obj.rotation_euler = (0.0, 0.0, 0.0)  
    obj.keyframe_insert(data_path="rotation_euler", frame=390)

    

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')

    # Set the current frame to 1 and update the scene
    bpy.context.scene.frame_set(1)

    '''
    Completion of the actions to bring the arm to a resting position
    '''


def aggancioCube(x, y, z, theta1, theta2, theta3, theta4):
    # Creating frames for the Cube object, which must move when grasped by the arm by following the Wrist_rotation bone.

    # Names from the scene
    armature_name = "Armature"      # Armature item name
    bone_name = "Wrist_rotation"    # Name of the bone
    object_name = "Cube"            # Name of the object to be connected

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')


    # Retrieve the references
    armature_obj = bpy.data.objects.get(armature_name)
    child_obj = bpy.data.objects.get(object_name)
    bone_obj = bpy.data.objects.get(bone_name)

    # Validation
    if armature_obj is None or armature_obj.type != 'ARMATURE':
        raise ValueError(f"The object '{armature_name}' It is not a valid armature.")
    if child_obj is None:
        raise ValueError(f"The object '{object_name}' doesn't exist.")
    if bone_name not in armature_obj.data.bones:
        raise ValueError(f"The bone '{bone_name}' it does not exist in the armature '{armature_name}'.")

    # Set the constraint "Child Of" of objects object_name and bone_name
    child_of = child_obj.constraints.new(type='CHILD_OF')
    child_of.name = "Child Of"
    child_of.target = armature_obj
    child_of.subtarget = bone_name


    # Set the initial influence
    child_of.influence = 0.0  # 0% di influence

    # Inserts frames for the Cube object to vary the influence based on the arm's movements.
    # Set the influence to 0 from frame 1 to frame 150
    frame_num = 1
    child_of.keyframe_insert(data_path="influence", frame=frame_num)

    frame_num = 210
    child_of.keyframe_insert(data_path="influence", frame=frame_num)

    # === Applay "SET INVERSE" ===
    bpy.ops.object.mode_set(mode='OBJECT')  # Make sure we are in Object Mode
    bpy.context.view_layer.objects.active = child_obj
    bpy.ops.constraint.childof_set_inverse(constraint=child_of.name, owner='OBJECT')

    # Set the influence for transport
    child_of.influence = 1.0  # 100% di influence

    frame_num = 211
    child_of.keyframe_insert(data_path="influence", frame=frame_num)

    frame_num = 330
    child_of.keyframe_insert(data_path="influence", frame=frame_num)

    # Set the influence to 0% since the release of the Cube
    child_of.influence = 0.0  # 0% di influence

    frame_num = 331
    child_of.keyframe_insert(data_path="influence", frame=frame_num)

    frame_num = 410
    child_of.keyframe_insert(data_path="influence", frame=frame_num)



    # Set the Location of the Cube from frame 1 to frame 330
    frame_start = 1   # Frame from which to start the new position
    frame_end = 330     # Frame at which the animation ends
    start_location = (x, y, z)  # Starting position (x, y, z)
    
    # determination of the z_R angle of the Cube object in the initial position
    # Arctangent with quadrant handling
    #z_R = math.atan2(y, x)  # in radians
    #start_rotation = (0.0, 0.0, z_R)  # Initial angular position (x_R, y_R, z_R)
    
    for f in range(frame_start +1, frame_end + 1 ):
        bpy.context.scene.frame_set(f)
        child_obj.location = start_location
        child_obj.keyframe_insert(data_path="location", frame=f)
        #child_obj.rotation_euler = start_rotation
        child_obj.keyframe_insert(data_path="rotation_euler", frame=f)

    '''
    End of the actions for attaching the Cube object to the Wrist_rotation bone
    '''

def sgancioCube():
    # Set the Location and Rotation for the Cube—which is no longer a "Child of" (with influence at 0.0)—from frame 331 to frame 410.    
    
    # Names from the scene
    armature_name = "Armature"      # armature object name
    bone_name = "Wrist_rotation"    # Name of the bone
    object_name = "Cube"            # Name of the object to be connected

    # Return to object mode
    bpy.ops.object.mode_set(mode='OBJECT')


    # Retrieve the references
    armature_obj = bpy.data.objects.get(armature_name)
    child_obj = bpy.data.objects.get(object_name)
    bone_obj = bpy.data.objects.get(bone_name)

     # Set the Location for the Cube object—which is no longer a "Child of" (with influence at 0.0)—from frame 331 to frame 410.    
    frame_start = 330   # Frame da cui iniziare la nuova posizione
    frame_end = 410     # Frame at which the animation ends
    # Global position (world coordinates)
    world_pos = child_obj.matrix_world.translation.copy()
    new_location = (world_pos.x,  world_pos.y , world_pos.z )  # New position (x, y, z)
    # Global rotation (world coordinates)
    world_rot = child_obj.matrix_world.to_euler()
    new_rotation = (world_rot[0],  world_rot[1] , world_rot[2] )  # New rotation (x, y, z)

        
    for f in range(frame_start + 1, frame_end + 1):
        bpy.context.scene.frame_set(f)
        child_obj.location = new_location
        child_obj.keyframe_insert(data_path="location", frame=f)
        child_obj.rotation_euler = new_rotation
        child_obj.keyframe_insert(data_path="rotation_euler", frame=f)
    
    '''
    Completion of the actions for detaching the Cube object from the bone Wrist_rotation
    '''


def ruotaCube(x, y, z):
    # positions the Cube object to be picked up, aligning it with the center of the arm's base so that it can be grasped by the grippers. The arguments x, y, and z are the coordinates of the center of the Cube object to be picked up.
    
    # The rotation angle of the object Cube with respect to the Z-axis is calculated.
    # math.atan2() it is the arctangent function with quadrant handling
    rotZ = math.atan2(y, x)  # angle of rotation with respect to the Z-axis, in radians
    
    # the Cube object is rotated
    object_name = "Cube"
    # Check that the object exists in the scene before performing the rotation
    if object_name in bpy.data.objects:
        obj = bpy.data.objects[object_name]
        # Sets the rotation in radians rotZ on the Z axis
        obj.rotation_euler[0] = 0.   # Axis X
        obj.rotation_euler[1] = 0.   # Axis Y
        obj.rotation_euler[2] = rotZ # Axis Z
        
    # end of ruotaCube(x, y, z)


def posizioneCube():
    # detects the initial position of the Cube object
    # Name of the object to be read
    object_name = "Cube"  

    # Verify that the object exists in the scene
    if object_name in bpy.data.objects:
        obj = bpy.data.objects[object_name]
    
        # Position reading (global coordinates)
        location = obj.location  # Vector (x, y, z)
            
    # returns the values ​​of the location 
    return location
  
  
def posizioneTarget():
    # detects the position of the Circle object where the Cube object is to be placed
    # Name of the object to be read
    object_name = "Target"  

    # Verify that the object exists in the scene
    if object_name in bpy.data.objects:
        obj = bpy.data.objects[object_name]
    
        # Position reading (global coordinates)
        location = obj.location  # Vector (x, y, z)    
    # returns the location values
    return location

    
def rimuoviAnimazioni():
    # removal of previously created animations
    
    # Names from the scene
    armature_name = "Armature"      # armature object name
    object_name = "Cube"            # Object name 
    
    # Retrieve the references
    armature_obj = bpy.data.objects.get(armature_name)
    cube_obj = bpy.data.objects.get(object_name)
    
    # If the Armature and Cube objects have animation data, we remove it.
    if armature_obj.animation_data:
        armature_obj.animation_data_clear()
    if cube_obj.animation_data:
        cube_obj.animation_data_clear()
    
    # Removes the 'Child Of' constraint from the Cube object
    for c in list(cube_obj.constraints):
        if c.type == "CHILD_OF":
            cube_obj.constraints.remove(c)
   
    
    # removing animations of Cubo_Dati_Base
    object_name = "Cubo_Dati_Base" 
    cube_obj = bpy.data.objects.get(object_name)
    if cube_obj.animation_data:
        cube_obj.animation_data_clear()   
    
    
    # removing animations of Cubo_Dati_Arm
    object_name = "Cubo_Dati_Arm" 
    cube_obj = bpy.data.objects.get(object_name)
    if cube_obj.animation_data:
        cube_obj.animation_data_clear()   
    

    # removing animations of Cubo_Dati_Forearm
    object_name = "Cubo_Dati_Forearm" 
    cube_obj = bpy.data.objects.get(object_name)
    if cube_obj.animation_data:
        cube_obj.animation_data_clear()   
    
    # removing animations of Cubo_Wrist_Vertical
    object_name = "Cubo_Dati_Wrist_Vertical" 
    cube_obj = bpy.data.objects.get(object_name)
    if cube_obj.animation_data:
        cube_obj.animation_data_clear()   
    
    # removing animations of Cubo_Dati_Wrist_Rotation
    object_name = "Cubo_Dati_Wrist_Rotation" 
    cube_obj = bpy.data.objects.get(object_name)
    if cube_obj.animation_data:
        cube_obj.animation_data_clear()   

    # removing animations of Cubo_Dati_Gripper
    object_name = "Cubo_Dati_Gripper" 
    cube_obj = bpy.data.objects.get(object_name)
    if cube_obj.animation_data:
        cube_obj.animation_data_clear()   

    




def rilevaMattoncino():

    # Capture an image of the scene using the USB camera and detect the position of the small sponge (block).
    
    cap = None  # It will contain the object cv2.VideoCapture
    
    # Attempts to open the PC's default camera (index 0)
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():  # The camera is not open.
        mostra_popup("The script did not open the camera!", "Completed", 'INFO')
        return
    else:
        # "Warm up" the sensor (discard the first 10 frames to avoid black or overexposed photos)
        for _ in range(10):
            cap.read()
            time.sleep(0.05)
        # Captures the current frame and saves it to a file
        ret, frame = cap.read()
        if ret:
            #flip(frame, - 1) flips the image from right to left, and top to bottom (optional but convenient)
            frame = cv2.flip(frame, -1)
            filename = "snapshot.jpg"
            # Save the image to your computer using OpenCV
            cv2.imwrite("/Users/enrico/Documents/Blentinkerkit_new/Python/" + filename, frame)
            # release the camera
            cap.release()
        else:
            mostra_popup("The script did not save the photo", "Completed", 'INFO')

    
    # Determine, from the photograph in the file snapshot.jpg, the actual position of the brick that the arm needs to pick up.
    
    # 1. The image is loaded, and then a NumPy array containing the pixels is created from it
    # with three bytes for each to express the color. RGB is used to express the components
    # of the colors Red, Green, and Blue, whose levels each vary from 0 to 255.
    # They are placed into an array of size 3: [R, G, B] for each pixel.
    # The image dimensions in pixels are width x height

    # It is assumed that the photo from which the position of the sponge to be moved is to be determined is in the file snapshot.jpg.
    img = Image.open(r"C:\Users\Ciccio\Desktop\Blentinkerkit\python\snapshot.jpg") 
    pixels = img.load()
    width, height = img.size
    r_width = 800  # actual width of the image in mm
    r_height = 400   # actual height of the image in mm
    img_array = np.array(img)
    print("The image dimensions are: ", width, height, "pixel")


    # 2. Define the minimum and maximum range for each channel (R, G, B)
    lower_bound = np.array([70, 80, 80])   # [R_min, G_min, B_min]
    upper_bound = np.array([80, 90, 100])  # [R_max, G_max, B_max]

    # 3. Find the pixels that fall within the range for all three channels
    maschera = np.all((img_array >= lower_bound) & (img_array <= upper_bound), axis=-1)


    # 4. Obtain the coordinates (y, x indices) of the identified pixels and their centroid
    coordinata_y, coordinata_x = np.where(maschera)



    if (len(coordinata_x)!=0  and len(coordinata_y) != 0) :
        print(f"Find {len(coordinata_x)} pixel of the color within the specified color range.")
        x_p = sum(coordinata_x)// len(coordinata_x)
        y_p = sum(coordinata_y)// len(coordinata_y)
        x_b = x_p*(r_width/width)-r_width/2         # abscissa (in mm) of the center of mass of the object 'Cube' with respect to the center of the image
        y_b = r_height - y_p*(r_height/height)      # y-coordinate (in mm) of the center of gravity of the 'Cube' object, relative to the bottom edge of the image
        #print("The center of gravity the pixels of the specified color is located at the pixel: ", x_p, y_p)
        #print("The center of gravity of the pixels of the specified color has coordinates: ", np.int64(x_b), "mm",np.int64(y_b),"mm")  
        
        # Position the Cube object at the location of the actual brick as detected in the photograph.
        object_name = "Cube"
        # Verify that the object exists in the scene before positioning it.
        if object_name in bpy.data.objects:
            obj = bpy.data.objects[object_name]
            #Set the Cube's location
            obj.location.x = x_b/1000           # x-position in meters of the center of the Cube object
            obj.location.y = y_b/1000           # y-position in meters of the center of the Cube object
            obj.location.z = dz/2               # z-position in meters of the center of the Cube object
    else:
        print("There are no pixels within the specified color range!")

# end of rilevaMattoncino()

    
def mostra_popup(messaggio="", titolo="Notice", icona='INFO'):
    def disegna(self, context):
        self.layout.label(text=messaggio)

    bpy.context.window_manager.popup_menu(disegna, title=titolo, icon=icona)
    
# end of mostra_popup()



def main():
    # main defines the order of function execution
    
    rimuoviAnimazioni()             # removes previous animations
    
    #rilevaMattoncino()              # detects the position of the brick in the photograph
    
    (x, y, z) = posizioneCube()     # determine the position of the Cube object to be picked up
    
    ruotaCube(x, y, z)              # Rotate the Cube object to be picked up, aligning it with the arm.
    
    (theta1, theta2, theta3, theta4) = angoliPresaRilascioCube(x, y, z)       
    presaCube(theta1, theta2, theta3, theta4)
    
    aggancioCube(x, y, z, theta1, theta2, theta3, theta4)
    
    (tx, ty, tz) = posizioneTarget()
    (theta1, theta2, theta3, theta4) = angoliPresaRilascioCube(tx, ty, tz)
    trasportoCube(theta1, theta2, theta3, theta4)
    sgancioCube()
   
    braccioaRiposo(theta1, theta2, theta3, theta4)
    

# auxiliary programs



# main program
main()
