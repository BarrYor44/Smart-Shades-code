# CIT 381 – Fall 2025
# Author: Yordy Barrera, Zachary Barndenburg, Ben Hudson
# Created: October 20th 2025
# Final Project - Automatic Blinds System
# Code for our autimatic blinds system taking data from a motion sensor, Weather API, and temperature sensor
# checks the fields and makes the decision to open and close blinds depending on the data, two buttons are
# added to change to manual mode and a button to control the blinds while in manual mode.

# Imported the nesesary libraries
import urllib.request
import json, time
from gpiozero import OutputDevice, MotionSensor, MCP3208, Button
from time import sleep

# Declared the MCP3208 ADC for temperature reading
ch0 = MCP3208(channel=0, differential=False, max_voltage=3.3)
# Weather API Key
API_KEY = "36dac2c09cb6466594c234927250311"
# Declared GPIO pins for stepper motor and motion sensor
pins = [22, 27, 18, 17]
motion = MotionSensor(21)
last_motion = time.time()

# Motion detection threshold (in seconds) for no activity
detection_threshold = 30

coil_pins = [OutputDevice(pin) for pin in pins]
# Stepper motor half-step sequence
halfstep_seq = [
    [1, 0, 0, 0],
    [1, 1, 0, 0],
    [0, 1, 0, 0],
    [0, 1, 1, 0],
    [0, 0, 1, 0],
    [0, 0, 1, 1],
    [0, 0, 0, 1],
    [1, 0, 0, 1]
]

zipcode = input("Enter Zip: ")

# Declared buttons for changing modes and manual control
button_mode = Button(26)  # Toggle MANUAL/AUTO mode
button_manual = Button(16)  # Manual open/close button

# Set initial states
blinds_open_state = False
manual_mode = False

# temperature sensor thresholds
HOT_THRESHOLD = 85  # too hot close blinds
COOL_THRESHOLD = 84  # cool enough to open blinds
DAY_CONDITIONS = ["sunny", "clear"]


# function to get current weather conditions
def current_conditions(zipcode):
    apiurl = f"http://api.weatherapi.com/v1/current.json?key={API_KEY}&q={zipcode}&aqi=no"
    url = urllib.request.urlopen(apiurl)
    data = json.loads(url.read().decode())
    current = data["current"]
    return [
        current["precip_in"],
        current["condition"]["text"]
    ]


# function to step the motor
def step_motor(steps, delay=0.002, direction=1):
    seq = halfstep_seq if direction == 1 else halfstep_seq[::-1]
    for _ in range(abs(steps)):
        for halfstep in seq:
            for pin, value in zip(coil_pins, halfstep):
                pin.on() if value else pin.off()
            sleep(delay)


# function to check motion sensor
def check_motion():
    global last_motion
    last_motion = time.time()
    print("motion detected")


motion.when_motion = check_motion


# toggle button fuction to change between MANUAL and AUTOMATIC modes
def toggle_mode():
    global manual_mode
    manual_mode = not manual_mode

    if manual_mode:
        print("\nMANUAL MODE ACTIVETED")
    else:
        print("\nAUTOMATIC MODE ACTIVETED")


button_mode.when_pressed = toggle_mode


# Toggle button function for manual control of blinds
# one press = open/close blinds
# Will not work if in AUTOMATIC mode
def manual_control():
    global blinds_open_state, manual_mode

    if not manual_mode:
        print("System is in Auto mode")
        return

    print("\nMANUAL")

    if blinds_open_state:
        print("MANUAL: Closing blinds")
        step_motor(200, direction=1)
        blinds_open_state = False
    else:
        print("MANUAL: Opening blinds")
        step_motor(200, direction=-1)
        blinds_open_state = True


button_manual.when_pressed = manual_control


# main fuction to control automatoc blind logic
def blind_open(zipcode):
    global blinds_open_state, last_motion, manual_mode

    # stops automatic checks if in manual mode
    if manual_mode:
        print("System is in Manual Mode)")
        return

    # checks for last motion time and compares to threshold
    # if no motion detected for threshold time, close blinds until motion detected again
    if time.time() - last_motion > detection_threshold:

        if motion.motion_detected:
            last_motion = time.time()
            print("Motion detected while closed")
            print("No motion")

            if blinds_open_state:
                print("Closing blinds due to no motion")
                step_motor(200, direction=1)
                blinds_open_state = False
            else:
                print("Blinds already closed")

            return

    # If motion is detected within the threshold, proceed with weather and temperature checks
    current = current_conditions(zipcode)
    _, condition = current
    condition_lower = condition.lower()

    acceptable = any(word in condition_lower for word in DAY_CONDITIONS)

    temp_celcius = ch0.voltage * 100
    temp_farenheit = (temp_celcius * (9 / 5)) + 32

    # DEBUG OUTPUT
    print("\n--- DEBUG ---")
    print(f"Condition: {condition}")
    print(f"Sunny/Clear: {acceptable}")
    print(f"Temperature: {temp_farenheit:.2f} F")
    print(f"Blinds currently open: {blinds_open_state}")
    print("--- END DEBUG ---")

    # If blinds are open, check if they need to be closed
    if blinds_open_state:
        if not acceptable:
            print("Closing blinds")
            step_motor(200, direction=1)
            blinds_open_state = False
            return

        if temp_farenheit >= HOT_THRESHOLD:
            print("Room too hot Closing blinds")
            step_motor(200, direction=1)
            blinds_open_state = False
            return

    # if blinds are closed, check if they can be opened
    if not blinds_open_state:
        if acceptable and temp_farenheit <= COOL_THRESHOLD:
            print("Opening blinds")
            step_motor(200, direction=-1)
            blinds_open_state = True
            return


# MAIN LOOP


try:
    while True:
        blind_open(zipcode)
        sleep(5)

except KeyboardInterrupt:
    print("\nProgram interrupted by user")

finally:
    for pin in coil_pins:
        pin.off()

