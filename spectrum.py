import pygame
import random
import sys

# --- 配置 ---
WIDTH, HEIGHT = 800, 600
CELL_SIZE = 8  # 每个像素粒子的大小（越小越精细，但计算量越大）
COLS = WIDTH // CELL_SIZE
ROWS = HEIGHT // CELL_SIZE
FPS = 60

# --- 材质 ID ---
EMPTY = 0
SAND = 1
WATER = 2
STONE = 3
WOOD = 4
FIRE = 5
SMOKE = 6
ACID = 7
STEAM = 8

# --- 颜色定义 (R, G, B) ---
# 为了模拟真实感，我们在绘制时会稍微随机化颜色
COLORS = {
    EMPTY: (0, 0, 0),
    SAND: (194, 178, 128),
    WATER: (0, 100, 255),
    STONE: (120, 120, 120),
    WOOD: (139, 69, 19),
    FIRE: (255, 69, 0),
    SMOKE: (100, 100, 100),
    ACID: (50, 255, 50),
    STEAM: (200, 200, 255)
}

# --- 初始化 ---
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("原子化学模拟器 - 改变材质、形状与颜色")
clock = pygame.time.Clock()

# 世界网格：存储每个格子的材质ID
grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]

def get_neighbors(r, c):
    """获取周围的坐标，用于化学判断"""
    neighbors = []
    for i in range(-1, 2):
        for j in range(-1, 2):
            if i == 0 and j == 0: continue
            nr, nc = r + i, c + j
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                neighbors.append((nr, nc))
    return neighbors

def update_grid():
    """核心模拟循环：物理 + 化学"""
    global grid
    # 创建一个新网格以避免在同一步骤中多次处理同一个粒子
    # 注意：为了性能，这里也可以用原地更新，但逻辑会更复杂。
    # 简单的从下往上遍历通常能解决下落问题。
    
    # 为了简化演示，我们使用原地更新，但遍历顺序有讲究
    # 从下往上遍历（处理重力），从左到右或随机
    
    changes = [] # 记录需要改变的操作，避免遍历时直接修改导致逻辑错误
    
    for r in range(ROWS - 1, -1, -1):
        for c in range(COLS):
            p_type = grid[r][c]
            
            if p_type == EMPTY:
                continue
            
            # --- 化学反应逻辑 (Chemistry) ---
            # 检查周围
            reacted = False
            
            # 1. 火烧木头 -> 传播火
            if p_type == FIRE:
                # 火有概率熄灭变成烟
                if random.random() < 0.05:
                    grid[r][c] = SMOKE
                    continue
                elif random.random() < 0.02:
                    grid[r][c] = EMPTY
                    continue
                
                # 传播给木头
                for nr, nc in get_neighbors(r, c):
                    if grid[nr][nc] == WOOD:
                        if random.random() < 0.1: # 点燃概率
                            grid[nr][nc] = FIRE
            
            # 2. 酸腐蚀石头/木头 -> 自身消失，对方消失
            if p_type == ACID:
                # 酸会随着时间变为空气（挥发），或者向下移动
                for nr, nc in get_neighbors(r, c):
                    if grid[nr][nc] in [STONE, WOOD, SAND]:
                        if random.random() < 0.1:
                            grid[nr][nc] = SMOKE # 腐蚀产生烟雾
                            grid[r][c] = EMPTY   # 酸消耗掉
                            reacted = True
                            break
                if reacted: continue

            # 3. 水灭火 -> 产生蒸汽
            if p_type == WATER:
                for nr, nc in get_neighbors(r, c):
                    if grid[nr][nc] == FIRE:
                        grid[nr][nc] = STEAM
                        grid[r][c] = STEAM
                        reacted = True
                        break
                if reacted: continue

            # --- 物理运动逻辑 (Physics) ---
            
            # 固体/固定物体 (石头, 木头)
            if p_type in [STONE, WOOD]:
                continue # 不动

            # 下落物体 (沙子, 水, 酸)
            if p_type in [SAND, WATER, ACID]:
                if r + 1 < ROWS:
                    below = grid[r+1][c]
                    # 如果下面是空的，或者是气体/火，就掉下去
                    if below == EMPTY or below in [FIRE, SMOKE, STEAM]:
                        grid[r+1][c] = p_type
                        grid[r][c] = below # 交换（气体上浮）
                    
                    # 如果是流体 (水, 酸)，且下面堵住了，尝试往旁边流
                    elif p_type in [WATER, ACID]:
                        direction = random.choice([-1, 1])
                        if 0 <= c + direction < COLS:
                            side_below = grid[r+1][c + direction]
                            if side_below == EMPTY or side_below in [FIRE, SMOKE]:
                                grid[r+1][c + direction] = p_type
                                grid[r][c] = side_below
                            else:
                                # 仅仅水平流动
                                side = grid[r][c + direction]
                                if side == EMPTY:
                                    grid[r][c + direction] = p_type
                                    grid[r][c] = EMPTY

                    # 沙子堆叠逻辑（简单的散落）
                    elif p_type == SAND:
                        direction = random.choice([-1, 1])
                        if 0 <= c + direction < COLS:
                            side_below = grid[r+1][c + direction]
                            if side_below == EMPTY or side_below in [WATER, ACID, FIRE]:
                                grid[r+1][c + direction] = p_type
                                grid[r][c] = side_below

            # 上升物体 (火, 烟, 蒸汽)
            if p_type in [FIRE, SMOKE, STEAM]:
                if r - 1 >= 0:
                    above = grid[r-1][c]
                    if above == EMPTY:
                        grid[r-1][c] = p_type
                        grid[r][c] = EMPTY
                    elif above in [WOOD, STONE, SAND]:
                        # 碰到顶了，向两边散开
                        direction = random.choice([-1, 1])
                        if 0 <= c + direction < COLS:
                            if grid[r][c+direction] == EMPTY:
                                grid[r][c+direction] = p_type
                                grid[r][c] = EMPTY
                
                # 气体随着时间消失
                if p_type in [SMOKE, STEAM] and random.random() < 0.02:
                    grid[r][c] = EMPTY


def draw():
    screen.fill((0, 0, 0))
    
    # 直接操作像素数组会更快，但为了代码可读性，这里用 rect
    # 对于 Python 来说，逐个画 rect 比较慢，但 100x100 的网格还可以接受
    for r in range(ROWS):
        for c in range(COLS):
            cell_id = grid[r][c]
            if cell_id != EMPTY:
                color = COLORS[cell_id]
                # 添加一点杂色，模拟材质质感
                if cell_id not in [FIRE, WATER]: 
                    noise = random.randint(-10, 10)
                    color = tuple(max(0, min(255, x + noise)) for x in color)
                
                # 火焰闪烁效果
                if cell_id == FIRE:
                     noise = random.randint(-30, 30)
                     color = (max(200, min(255, 255 + noise)), max(0, min(150, 69 + noise)), 0)

                pygame.draw.rect(screen, color, (c * CELL_SIZE, r * CELL_SIZE, CELL_SIZE, CELL_SIZE))
    
    # UI 提示
    font = pygame.font.SysFont("Arial", 16)
    text = f"Current: {current_tool_name} (Press 1-7 to Switch)"
    surface = font.render(text, True, (255, 255, 255))
    screen.blit(surface, (10, 10))
    
    pygame.display.flip()

# --- 主循环 ---
running = True
current_tool = SAND
current_tool_name = "SAND"
brush_size = 3

tools = {
    pygame.K_1: (SAND, "SAND"),
    pygame.K_2: (WATER, "WATER"),
    pygame.K_3: (STONE, "STONE (Wall)"),
    pygame.K_4: (WOOD, "WOOD (Flammable)"),
    pygame.K_5: (FIRE, "FIRE"),
    pygame.K_6: (ACID, "ACID (Corrosive)"),
    pygame.K_7: (EMPTY, "ERASER")
}

while running:
    clock.tick(FPS)
    
    # 1. 处理输入
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key in tools:
                current_tool, current_tool_name = tools[event.key]
            if event.key == pygame.K_r: # Reset
                grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]

    # 鼠标绘制
    if pygame.mouse.get_pressed()[0]:
        mx, my = pygame.mouse.get_pos()
        c = mx // CELL_SIZE
        r = my // CELL_SIZE
        # 笔刷范围
        for i in range(-brush_size, brush_size + 1):
            for j in range(-brush_size, brush_size + 1):
                if 0 <= r + i < ROWS and 0 <= c + j < COLS:
                    # 只有空气可以画，或者橡皮擦可以擦除一切
                    if grid[r+i][c+j] == EMPTY or current_tool == EMPTY:
                        # 增加一点随机性，让喷洒更自然
                        if random.random() > 0.1:
                            grid[r+i][c+j] = current_tool

    # 2. 模拟物理与化学
    update_grid()
    
    # 3. 渲染
    draw()

pygame.quit()
sys.exit()