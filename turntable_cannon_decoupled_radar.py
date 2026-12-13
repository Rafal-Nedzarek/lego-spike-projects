from hub import port, light, light_matrix, sound, motion_sensor
import runloop, motor, distance_sensor, color

# Ports
RADAR_MOTOR = port.B
TURRET_MOTOR = port.C
CANNON_MOTOR = port.D
DISTANCE_SENSOR = port.A

# Radar settings
RADAR_EDGE_LEFT = -175
RADAR_EDGE_RIGHT = 175
RADAR_SPEED = 250

# Cannon settings
CANNON_READY = 220
CANNON_SHOT_CYCLE = 360
CANNON_SHOT_SPEED = 1000
CANNON_TURN_SPEED = 250
TRIGGER_DISTANCE_MM = 700

target = {
    "detecting": False,
    "first_detection_start": None,
    "first_detection_end": None,
    "first_detection_middle": None,
    "second_detection_start": None,
    "second_detection_end": None,
    "second_detection_middle": None,
    "calculated_position": None,
    "acquired": False,
    "aimed_at": False,
    "behind": False
}

async def reset_target_state():
    target.update(
        {
            "detecting": False,
            "first_detection_start": None,
            "first_detection_end": None,
            "first_detection_middle": None,
            "second_detection_start": None,
            "second_detection_end": None,
            "second_detection_middle": None,
            "calculated_position": None,
            "acquired": False,
            "aimed_at": False,
            "behind": False
        }
    )

async def setup():
    light.color(0, color.RED)
    light.color(1, color.RED)
    light_matrix.clear()


async def detect_target():
    while True:
        await runloop.sleep_ms(1)
        distance = distance_sensor.distance(DISTANCE_SENSOR)
        if not target["acquired"] and not target["behind"]:
            if not target["detecting"]:
                if distance != -1 and distance <= TRIGGER_DISTANCE_MM:# -1 means nothing detected
                    sound.beep()
                    target["detecting"] = True
                    if target["first_detection_start"] is None:
                        target["first_detection_start"] = motor.absolute_position(RADAR_MOTOR)
                    else:
                        target["second_detection_start"] = motor.absolute_position(RADAR_MOTOR)
            else:
                if distance != -1 and distance <= TRIGGER_DISTANCE_MM:
                    sound.beep()
                else:
                    target["detecting"] = False
                    # note to myself: 0 is falsy, use `is None` instead of `not`
                    if target["first_detection_end"] is None:
                        target["first_detection_end"] = motor.absolute_position(RADAR_MOTOR)
                        print(target)
                        # TODO: might be solved elsewhere now, but keep an eye out for TypeError: unsupported types for __add__: 'int', 'NoneType'
                        target["first_detection_middle"] = round((target["first_detection_end"] + target["first_detection_start"]) / 2)
                        print("first detection:", target["first_detection_middle"])
                    else:
                        target["second_detection_end"] = motor.absolute_position(RADAR_MOTOR)
                        print(target)
                        # TODO: might be solved elsewhere now, but keep an eye out for TypeError: unsupported types for __add__: 'int', 'NoneType'
                        target["second_detection_middle"] = round((target["second_detection_end"] + target["second_detection_start"]) / 2)
                        print("second detection:", target["second_detection_middle"])
                        print(target)
                        # because math is not mathing when the target is behind
                        if abs(target["first_detection_middle"]) >= 140 or abs(target["second_detection_middle"]) >= 140:
                            target["behind"] = True
                        else:
                            # TODO: might be solved elsewhere now, but keep an eye out for TypeError: unsupported types for __add__: 'int', 'NoneType'
                            target["calculated_position"] = round((target["second_detection_middle"] + target["first_detection_middle"]) / 2)
                            target["acquired"] = True
                            print("final target:", target["calculated_position"])
        

async def radar_sweep():
    await setup()
    # TODO: when target["acquired"], move the sensor to 0 --> then maybe shoot only if still sensing
    while True:
        await runloop.sleep_ms(1)
        if not target["acquired"] and not target["behind"]:
            await motor.run_to_absolute_position(RADAR_MOTOR, RADAR_EDGE_LEFT, RADAR_SPEED, direction=motor.COUNTERCLOCKWISE)
            await motor.run_to_absolute_position(RADAR_MOTOR, RADAR_EDGE_RIGHT, RADAR_SPEED, direction=motor.CLOCKWISE)


async def rotate_turret():
    while True:
        await runloop.sleep_ms(1)
        if target["behind"]:
            await motor.run_for_degrees(TURRET_MOTOR, 540, CANNON_TURN_SPEED)
            await reset_target_state()
        elif target["acquired"] and not target["aimed_at"]:
            print("target pos: ", target["calculated_position"])
            print("initial yaw: ", motion_sensor.tilt_angles()[0])
            # times 3 because it takes 3 turns of the small cog for 1 turn of the turntable
            # TODO: explain negative value
            await motor.run_for_degrees(TURRET_MOTOR, target["calculated_position"]*-3, CANNON_TURN_SPEED)
            target["aimed_at"] = True
            print("final yaw: ", motion_sensor.tilt_angles()[0])


async def fire_cannon():
    # TODO: make this faster by stretching and holding when target["acquired"]
    while True:
        await runloop.sleep_ms(1)
        if target["aimed_at"]:
            await motor.run_for_degrees(CANNON_MOTOR, CANNON_SHOT_CYCLE, CANNON_SHOT_SPEED)
            await reset_target_state()


runloop.run(radar_sweep(), detect_target(), rotate_turret(), fire_cannon())