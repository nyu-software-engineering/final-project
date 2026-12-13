WINDOW = 10


def tilt_level(recent_nets, starting_stack):
    lost = -sum(recent_nets[-WINDOW:])
    return min(max(lost / starting_stack, 0.0), 1.0)