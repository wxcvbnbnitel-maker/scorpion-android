import math, time
import pygame

pygame.init()
info = pygame.display.Info()
screen = pygame.display.set_mode((info.current_w or 1280, info.current_h or 720), pygame.FULLSCREEN)
W, H = screen.get_size()
clock = pygame.time.Clock()

WHITE, CYAN, GRID = (230, 240, 250), (80, 210, 255), (22, 44, 54)
BODY_Y = 1.1
CAM_Y, CAM_Z, TILT, FOV = 3.2, -11.0, math.radians(12), math.radians(55)
font = pygame.font.Font(None, max(20, H // 22))
small = pygame.font.Font(None, max(16, H // 30))

# orbit camera state (original: EditorCamera)
yaw, pitch, zoom = 0.0, 0.0, 1.0

def view(p, spin=0.0, bob=0.0):
    x, y, z = p
    c, s = math.cos(spin), math.sin(spin)
    x, z, y = x*c + z*s, -x*s + z*c, y + bob
    # orbit around the scorpion
    y -= BODY_Y
    c, s = math.cos(yaw), math.sin(yaw)
    x, z = x*c + z*s, -x*s + z*c
    c, s = math.cos(pitch), math.sin(pitch)
    y, z = y*c + z*s, -y*s + z*c
    y += BODY_Y
    # into camera space
    y -= CAM_Y
    z -= CAM_Z * zoom
    c, s = math.cos(TILT), math.sin(TILT)
    y, z = y*c + z*s, -y*s + z*c
    return x, y, z

def focal():
    return (W / 2) / math.tan(FOV / 2)

def proj(v):
    f = focal() / v[2]
    return (W/2 + v[0]*f, H/2 - v[1]*f), f

def line(a, b, color, thick, spin=0.0, bob=0.0):
    a, b = view(a, spin, bob), view(b, spin, bob)
    near = 0.2
    if a[2] < near and b[2] < near:
        return
    if a[2] < near or b[2] < near:
        if a[2] < near:
            a, b = b, a
        k = (a[2] - near) / (a[2] - b[2])
        b = tuple(a[i] + (b[i] - a[i])*k for i in range(3))
    pa, fa = proj(a)
    pb, fb = proj(b)
    pygame.draw.line(screen, color, pa, pb, max(1, int(thick*(fa+fb)/2)))

def add(a, b):
    return (a[0]+b[0], a[1]+b[1], a[2]+b[2])

def scene(t):
    items = []   # (depth, kind, data) painted far to near
    spin = math.radians(8 * math.sin(t*0.45))
    bob = 0.05 * math.sin(t*2)

    def rod(a, b, th, col=WHITE):
        d = (view(a, spin, bob)[2] + view(b, spin, bob)[2]) / 2
        items.append((d, 0, (a, b, col, th)))

    def ball(p, dia, col=CYAN):
        items.append((view(p, spin, bob)[2] - 0.05, 1, (p, dia, col)))

    # body: rings around each segment
    xs = [-1.25, -0.8, -0.3, 0.25, 0.75, 1.15]
    rs = [0.24, 0.31, 0.34, 0.32, 0.27, 0.20]
    for i, x in enumerate(xs):
        rx = (0.38 if i in (0, 5) else 0.48) * 0.43
        ry, rz = rs[i]*0.43, rs[i]*0.8*0.43
        for j in range(3):
            ang = math.radians(j*60)
            pts = []
            for k in range(21):
                u = k/20 * math.tau
                pts.append((x + rx*math.cos(u),
                            BODY_Y + ry*math.sin(u)*math.cos(ang),
                            rz*math.sin(u)*math.sin(ang)))
            for a, b in zip(pts, pts[1:]):
                rod(a, b, 0.012)
        ball((x, BODY_Y, 0), 0.06)
    for i in range(5):
        rod((xs[i]+0.15, BODY_Y, 0), (xs[i+1]-0.15, BODY_Y, 0), 0.035)

    # eight walking legs
    for side in (-1, 1):
        for i, x in enumerate([-0.95, -0.42, 0.18, 0.72]):
            hip = (x, BODY_Y-0.08, side*0.18)
            phase = t*4.0 + i*0.9 + (0 if side < 0 else math.pi)
            stride = math.sin(phase)*0.22
            lift = max(0, math.cos(phase))*0.18
            knee = (x + side*0.42, hip[1]-0.24+lift, side*0.55 + stride)
            foot = (x + side*0.78 + stride, 0.16+lift, side*0.82)
            rod(hip, knee, 0.045)
            rod(knee, foot, 0.035)
            ball(hip, 0.09)
            ball(knee, 0.075, WHITE)
            ball(foot, 0.055, WHITE)

    # claws
    spread = 0.12 + 0.05*math.sin(t*2)
    for side in (-1, 1):
        shoulder = (1.0, BODY_Y+0.02, side*0.18)
        elbow = (1.62, BODY_Y-0.12, side*0.48)
        palm = (2.05, BODY_Y-0.02, side*0.62)
        rod(shoulder, elbow, 0.055)
        rod(elbow, palm, 0.06)
        ball(elbow, 0.1)
        for s in (spread, -spread):
            rod(palm, add(palm, (0.48, s, side*0.10)), 0.025)

    # tail and stinger
    pts = []
    for i in range(7):
        u = i/6
        a = math.sin(u*math.pi/2)
        pts.append((-1.22 - 0.48*a,
                    BODY_Y + 0.18 + 1.45*a + 0.08*math.sin(t*1.7+u*2),
                    0.10*math.sin(t*1.2+u*2)))
    for i, p in enumerate(pts):
        ball(p, 0.11 - i*0.006, CYAN if i % 2 == 0 else WHITE)
    for a, b in zip(pts, pts[1:]):
        rod(a, b, 0.04)
    base = add(pts[-1], (-0.04, 0.05, 0))
    tip = add(pts[-1], (-0.30, 0.34, 0))
    rod(base, add(pts[-1], (-0.17, 0.19, 0)), 0.09)
    rod(base, tip, 0.035)

    items.sort(key=lambda it: -it[0])
    return items, spin, bob

def draw(t):
    screen.fill((0, 0, 0))
    for i in range(41):
        v = -20 + i
        line((v, 0.02, -20), (v, 0.02, 20), GRID, 0)
        line((-20, 0.02, v), (20, 0.02, v), GRID, 0)
    items, spin, bob = scene(t)
    for _, kind, d in items:
        if kind == 0:
            a, b, col, th = d
            line(a, b, col, th, spin, bob)
        else:
            p, dia, col = d
            v = view(p, spin, bob)
            if v[2] > 0.2:
                pos, f = proj(v)
                pygame.draw.circle(screen, col, pos, max(2, dia*f/2))
    screen.blit(font.render("SCORPION 3D  |  WIREFRAME ANIMATION", True, CYAN), (30, 20))
    screen.blit(small.render("Drag to orbit  |  Pinch to zoom  |  Back to exit", True, WHITE), (30, 30 + font.get_height()))

def main():
    global yaw, pitch, zoom
    fingers, start, running = {}, time.time(), True
    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_AC_BACK)):
                running = False
            elif e.type == pygame.FINGERDOWN:
                fingers[e.finger_id] = (e.x*W, e.y*H)
            elif e.type == pygame.FINGERUP:
                fingers.pop(e.finger_id, None)
            elif e.type == pygame.FINGERMOTION:
                new = (e.x*W, e.y*H)
                old = fingers.get(e.finger_id, new)
                if len(fingers) == 1:
                    yaw -= (new[0]-old[0]) / W * 4
                    pitch = max(-0.3, min(1.2, pitch + (new[1]-old[1]) / H * 2))
                elif len(fingers) >= 2:
                    other = next(p for k, p in fingers.items() if k != e.finger_id)
                    before, after = math.dist(old, other), math.dist(new, other)
                    if after > 1:
                        zoom = max(0.45, min(2.5, zoom * before / after))
                fingers[e.finger_id] = new
        draw(time.time() - start)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == "__main__":
    main()
