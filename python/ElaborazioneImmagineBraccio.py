from PIL import Image
import matplotlib.pyplot as plt
import numpy as np


# 1. The image is loaded, and then a NumPy array containing the pixels is created from it
# with three bytes for each to express the color. The components are expressed with RGB,
# the colors Red, Green, and Blue, whose levels each vary from 0 to 255.
# They are placed into an array of size 3: [R, G, B] for each pixel.
# The image dimensions in pixels are width x height.



img = Image.open('snapshot.jpg')
pixels = img.load()
width, height = img.size
r_width = 800  # actual width of the image in mm
r_height = 400   # actual height of the image in mm
img_array = np.array(img)
print("The image dimensions are: ", width,"x", height, "pixel")


# 2. Define the minimum and maximum range for each channel (R, G, B)
lower_bound = np.array([60, 70, 80])   # [R_min, G_min, B_min]
upper_bound = np.array([80, 90, 100])  # [R_max, G_max, B_max]

# 3. Find the pixels that fall within the range for all three channels
maschera = np.all((img_array >= lower_bound) & (img_array <= upper_bound), axis=-1)


# 4. Get the coordinates (y, x indices) of the identified pixels and their center of gravity
coordinata_y, coordinata_x = np.where(maschera)



if (len(coordinata_x)!=0  and len(coordinata_y) != 0) :
    print(f"Find {len(coordinata_x)} pixel of the color within the specified color range.")
    x_p = sum(coordinata_x)// len(coordinata_x)
    y_p = sum(coordinata_y)// len(coordinata_y)
    x_b = x_p*(r_width/width)-r_width/2         # abscissa relative to the center of the image
    y_b = r_height - y_p*(r_height/height)      # ordinate relative to the bottom edge of the image
    print("The center of mass of the pixels of the specified color is at the pixel: ", x_p, y_p)
    print("The center of mass of the pixels of the specified color has coordinates: ", np.int64(x_b), "mm",np.int64(y_b),"mm")  
else:
    print("There are no pixels within the specified color range! ")



# 5. View the image and the pixels found
fig, ax = plt.subplots()
ax.imshow(img)
ax.scatter(coordinata_x, coordinata_y, color='yellow', s=10, label='Pixel target')
ax.legend()
plt.show()


