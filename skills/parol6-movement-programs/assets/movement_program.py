"""Commander movement starter: Cartesian lines, orbit, square and TCP pivots.
Start physical execution at the configured Ready pose with the expected tool.
Preview runs offline. Edit make_showcase() to create the requested movement.
"""

# EDIT THESE: fractions of the robot's configured maximum (controller limits apply).
# 0 = no motion commands; 1 = 100%. Acceleration is a separate fraction.
SPEED = 0.50
ACCEL = 0.25

import math
import sys
from dataclasses import dataclass

# Larger geometry; validated from the calibrated Ready work pose.
CENTER_FORWARD_MM = 70.0
LINE_HALF_LENGTH_MM = 80.0
Y_HALF_LENGTH_MM = 60.0
ORBIT_RADIUS_MM = 50.0
PIVOT_DEGREES = 10.0
MOVE_TIMEOUT_SECONDS = 90.0


def motion_enabled():
    """Validate before opening a client; zero never reaches the motion API."""
    for name, value in (('SPEED', SPEED), ('ACCEL', ACCEL)):
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or not 0.0 <= value <= 1.0):
            raise ValueError(f'{name} must be a finite number from 0 to 1.')
    if SPEED == 0 or ACCEL == 0:
        print('No motion: SPEED or ACCEL is zero.', flush=True)
        return False
    return True


def require_cartesian_start(angles):
    """Home establishes references; it is not the Cartesian demo work pose."""
    from parol6.hardware_profile import PROFILE
    if len(angles) != 6 or not all(math.isfinite(v) for v in angles):
        raise RuntimeError('Cannot verify the current joint position.')
    if max(abs(a-b) for a, b in zip(angles, PROFILE.default_work_pose_deg)) > 0.5:
        raise RuntimeError('This large routine starts at Ready. Press Ready in Commander, '
                           'wait for it to finish, then run the demo again. No demo motion sent.')


@dataclass
class Move:
    label: str
    end: list[float]
    via: list[float] | None = None
    samples: list[list[float]] | None = None
    joints: list[float] | None = None


def make_showcase(center):
    """Generate a finite path around a captured [x,y,z,rx,ry,rz] pose."""
    if center is None or len(center) != 6 or not all(math.isfinite(v) for v in center):
        raise ValueError('The start pose must contain six finite values.')
    if not (0 <= CENTER_FORWARD_MM <= 70 and 0 < LINE_HALF_LENGTH_MM <= 80 and 0 < Y_HALF_LENGTH_MM <= 60
            and 0 < ORBIT_RADIUS_MM <= 50
            and 0 < PIVOT_DEGREES <= 15):
        raise ValueError('Demo size is outside its checked workspace bounds.')
    start = list(center)
    center = start[:]
    center[1] += CENTER_FORWARD_MM
    moves = []
    previous = start[:]

    def offset(axis, amount):
        pose = center[:]
        pose[axis] += amount
        return pose

    def line(label, end):
        nonlocal previous
        # At most 1 mm / 1 degree per offline IK sample. Single Euler-axis
        # pivot sweeps have the same shortest rotation as MoveL's interpolation.
        count = max(2, math.ceil(max(abs(a-b) for a, b in zip(previous, end))))
        samples = [[a + (b-a)*i/count for a, b in zip(previous, end)]
                   for i in range(1, count+1)]
        moves.append(Move(label, end[:], samples=samples))
        previous = end[:]

    line("Approach open-space drawing center", center)

    # Exact Cartesian straight lines: the arm coordinates multiple joints.
    for axis, name in enumerate(('X', 'Y', 'Z')):
        half_length = Y_HALF_LENGTH_MM if axis == 1 else LINE_HALF_LENGTH_MM
        line(f'{name} line: first endpoint', offset(axis, -half_length))
        line(f'{name} line: across the center', offset(axis, half_length))
        line(f'{name} line: return', center)

    # One complete XY orbit about the captured point, orientation held fixed.
    def circle(angle):
        pose = center[:]
        pose[0] += ORBIT_RADIUS_MM * math.cos(angle)
        pose[1] += ORBIT_RADIUS_MM * math.sin(angle)
        return pose

    line('Orbit: approach', circle(0))
    for quadrant in range(4):
        a = quadrant * math.pi/2
        end = circle(a + math.pi/2)
        moves.append(Move(f'Orbit: quarter {quadrant+1}/4', end,
                          via=circle(a + math.pi/4),
                          samples=[circle(a + math.pi/2*i/24) for i in range(1, 25)]))
        previous = end[:]
    line('Orbit: return to center', center)

    # Square in a vertical XZ plane, using unblended straight edges.
    for index, (x, z) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))):
        corner = center[:]
        corner[0] += x * ORBIT_RADIUS_MM
        corner[2] += z * ORBIT_RADIUS_MM
        line(f'Vertical square: corner {index+1}', corner)
    line('Square: return', center)

    # Rotate the wrist around the TCP itself: XYZ stays fixed in space.
    # Small reversible sweeps avoid demanding a full wrist revolution.
    for axis, name in enumerate(('roll', 'pitch', 'yaw'), start=3):
        line(f'Fixed-point {name}: left', offset(axis, -PIVOT_DEGREES))
        line(f'Fixed-point {name}: right', offset(axis, PIVOT_DEGREES))
        line(f'Fixed-point {name}: return', center)
    line("Return to Ready before base sweeps", start)

    # Broad joint-space sweeps trace a large blue arc around the base, as in
    # the upstream showcase. The controller checks the owner J1 range when each move is planned.
    from parol6.hardware_profile import PROFILE
    for angle in (-75.0, -150.0, 0.0):
        joints = list(PROFILE.default_work_pose_deg)
        joints[0] = angle
        moves.append(Move(f'Base sweep: J1 {angle:g} degrees', start[:], joints=joints))
    return moves


def execute(client):
    """Use the existing host; never start or take ownership of a controller."""
    if not motion_enabled():
        return
    # Scale the completion timeout for intentionally slow settings.
    move_timeout = MOVE_TIMEOUT_SECONDS / min(SPEED / 0.50, math.sqrt(ACCEL / 0.25), 1.0)
    # Commander substitutes this actual offline class while building previews.
    # It has no live status/command acknowledgements; its planner still checks
    # the limits and every trajectory from the explicit Ready preview pose.
    preview_class = getattr(sys.modules.get(
        'waldo_commander.services.path_preview_client'), 'PathPreviewClient', ())
    preview = isinstance(client, preview_class)
    if preview:
        # This is the offline preview client only. Live execution below must
        # already be homed and at Ready; it never teleports or auto-homes.
        from parol6.hardware_profile import PROFILE
        client.teleport(list(PROFILE.default_work_pose_deg))
        center = client.pose()
    else:
        status = client.status()
        if status is None or not status.homed:
            raise RuntimeError('Home and Ready the robot in Commander before running this demo.')
        if any(not math.isfinite(v) or abs(v) > 0.01 for v in status.speeds):
            raise RuntimeError('Wait for the robot to stop before running the demo.')
        queue = client.queue()
        if queue is None or queue:
            raise RuntimeError('The controller must have an empty motion queue.')
        require_cartesian_start(status.angles)
        if not status.tool_status or status.tool_status[0] != 'NONE':
            raise RuntimeError('This owner demo is for the no-tool build; select NONE before running.')
        # Aggregate status.pose is a flattened 4x4 matrix (16 values).
        # The pose() API converts it to [x,y,z,rx,ry,rz] in mm/degrees.
        center = client.pose()
    moves = make_showcase(center)
    if not preview:
        offset = client.tcp_offset()
        if offset is None or len(offset) != 3 or not all(math.isfinite(v) for v in offset):
            raise RuntimeError('Cannot verify the current TCP offset. No demo motion sent.')
        # Recheck the start state before the first command. This is a quick
        # status check, not another trajectory-planning pass.
        fresh = client.status()
        if (fresh is None or not fresh.homed or len(fresh.angles) != 6
                or any(not math.isfinite(a) or abs(a-b) > 0.01
                       for a, b in zip(fresh.angles, status.angles))
                or any(not math.isfinite(v) or abs(v) > 0.01 for v in fresh.speeds)
                or client.queue() != [] or fresh.tool_status != status.tool_status
                or client.tcp_offset() != offset):
            raise RuntimeError('Robot state changed during startup. No demo motion sent; rerun from Ready.')
    print(f'Center XYZ: {center[:3]} mm; {len(moves)} moves, one pass.', flush=True)
    try:
        for number, move in enumerate(moves, 1):
            print(f'[{number}/{len(moves)}] {move.label}', flush=True)
            options = dict(speed=SPEED, accel=ACCEL, wait=False, timeout=move_timeout)
            if move.joints is not None:
                index = client.move_j(angles=move.joints, **options)
            elif move.via is None:
                index = client.move_l(move.end, **options)
            else:
                index = client.move_c(via=move.via, end=move.end, **options)
            if preview:
                if index is False:
                    raise RuntimeError(f'Preview rejected: {move.label}')
                continue
            # The API's wait=True convenience call discards a False timeout;
            # explicitly check completion before issuing the next motion.
            if index < 0 or not client.wait_command(index, timeout=move_timeout):
                raise RuntimeError(f'Move rejected or timed out: {move.label}')
    except BaseException:
        if preview:
            raise
        # Priority protective stop preserves enabled hold. Never release the
        # gravity-loaded arm, auto-reset a fault, or attempt a return on failure.
        try:
            if client.estop() != 1:
                print('STOP NOT ACKNOWLEDGED: use the physical E-stop.', flush=True)
        except Exception as stop_error:
            print(f'STOP FAILED: {stop_error}. Use the physical E-stop.', flush=True)
        raise
    print('Finished at the starting TCP pose; motors remain holding.', flush=True)


def main():
    """Commander calls main() for offline preview and script execution."""
    if not motion_enabled():
        return
    from parol6 import RobotClient
    with RobotClient() as robot:
        execute(robot)


if __name__ == '__main__':
    main()
