import asyncio
import sys
# pyrefly: ignore[missing-import]
import pygame
import math
import random

# Config

WIDTH, HEIGHT = 800, 600
FPS = 60
SPRINT_MULTIPLIER = 1.75
PLAYER_SPEED = 250
PLAYER_SIZE = 30
GRAVITY = 1200
JUMP_STRENGTH = -500
WORLD_HEIGHT = 30


# CONSTANTS
TILE_SIZE = 40
BLOCK_COLORS = {
1: (76, 153, 0),  # Grass
2: (134, 96, 67),  # Dirt
3: (115, 115, 115),  # Stone
4: (45, 45, 45),  # Bedrock
5: (101, 67, 33),  # Wood
6: (34, 120, 34),  # Leaves
}
PASSED_TILES = {0, 5, 6}  # Air, Wood, Leaves
UNBREAKABLE_BLOCKS = {0, 4}  # Bedrock
def generateCol(state, col):
    if col in state["generatedCols"]:
        return
    state["generatedCols"].add(col)
    s = state["seed"]
    surfaceRow = int(10 + math.sin((col + s) * 0.15) * 3 + math.sin((col + s) * 0.05) * 4 + math.sin((col + s) * 0.017) * 5)

    rng = random.Random(f"{state['seed']}_{col}")
    dirtDepth = rng.randint(2, 5)

    for row in range(surfaceRow, WORLD_HEIGHT):
        if row == WORLD_HEIGHT - 1:
            state["world"][(col, row)] = 4  # Bedrock
        elif row == surfaceRow:
            state["world"][(col, row)] = 1  # Grass
        elif row <= surfaceRow + dirtDepth:
            state["world"][(col, row)] = 2  # Dirt
        else:
            caveNoise = math.sin((col + s) * 0.2) + math.cos((row + s) * 0.25)
            if caveNoise < 1.2:
                state["world"][(col, row)] = 3  # Stone
    if rng.random() < 0.12:
        treeHeight = rng.randint(3, 5)
        for h in range(treeHeight):
            if surfaceRow - h >= 0:
                state["world"][(col, surfaceRow - h)] = 5  # Wood Trunk
        topRow = surfaceRow - treeHeight
        for leafCol in range(col - 2, col + 3):
            for leafRow in range(topRow - 2, topRow + 1):
                if (leafCol, leafRow) not in state["world"]:
                    state["world"][(leafCol, leafRow)] = 6  # Leaves
def resetGame():
    # Reset Game Var
    state = {
        "playerX": WIDTH // 2,
        "playerY": 100,
        "onGround": False,
        "velY": 0,
        "world": {},
        "generatedCols": set(),
        "seed": random.randint(0, 1000000),
        "selectedBlock": 1,
    }
    for col in range(-25, 25):
        generateCol(state, col)
    return state


async def runGame():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    try:
        import js
        js.document.addEventListener("contextmenu", js.eval("(e) => e.preventDefault()"))
    except Exception:
        pass
    pygame.display.set_caption("PyCraft 2D")
    clock = pygame.time.Clock()

    state = resetGame()
    running = True

    while running:
        dt = clock.tick(FPS) / 1000.0

        # Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    state = resetGame()
                elif pygame.K_1 <= event.key <= pygame.K_6:
                    state["selectedBlock"] = event.key - pygame.K_1 + 1


        # PLAYER MOVEMENT
        keys = pygame.key.get_pressed()

        playerCol = int(state["playerX"] // TILE_SIZE)
        for col in range(playerCol - 25, playerCol + 25):
            generateCol(state, col)

        moveX = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        speed = PLAYER_SPEED * (SPRINT_MULTIPLIER if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 1)
        state["playerX"] += moveX * speed * dt

        playerRect = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
        playerRect.center = (state["playerX"], state["playerY"])
        for row in range(WORLD_HEIGHT):
            for col in range(playerCol - 2, playerCol + 3):
                if state["world"].get((col, row), 0) not in PASSED_TILES:
                    tileRect = pygame.Rect(col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if playerRect.colliderect(tileRect):
                        if moveX > 0:
                            playerRect.right = tileRect.left
                        elif moveX < 0:
                            playerRect.left = tileRect.right
        state["playerX"], state["playerY"] = playerRect.center
        if (keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]) and state["onGround"]:
            state["velY"] = JUMP_STRENGTH
            state["onGround"] = False


        state["velY"] += GRAVITY * dt
        state["playerY"] += state["velY"] * dt
        playerRect = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
        playerRect.center = (state["playerX"], state["playerY"])
        state["onGround"] = False
        for row in range(WORLD_HEIGHT):
            for col in range(playerCol - 2, playerCol + 3):
                if state["world"].get((col, row), 0) not in PASSED_TILES:
                    tileRect = pygame.Rect(col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                    if playerRect.colliderect(tileRect):
                        if state["velY"] > 0:
                            playerRect.bottom = tileRect.top
                            state["velY"] = 0
                            state["onGround"] = True
                        elif state["velY"] < 0:
                            playerRect.top = tileRect.bottom
                            state["velY"] = 0
        state["playerX"], state["playerY"] = playerRect.center

        # Clear Screen
        screen.fill((135, 206, 235))
        # Draw World
        camX = state["playerX"] - WIDTH // 2
        camY = state["playerY"] - HEIGHT // 2
        mouseX, mouseY = pygame.mouse.get_pos()
        targetCol = int((mouseX + camX)) // TILE_SIZE
        targetRow = int((mouseY + camY)) // TILE_SIZE


        mouseButtons = pygame.mouse.get_pressed()
        if mouseButtons[0]:  # Left Click
            if state["world"].get((targetCol, targetRow), 0) not in UNBREAKABLE_BLOCKS:
                state["world"].pop((targetCol, targetRow), None)
        elif mouseButtons[2]:  # Right Click
            if state["world"].get((targetCol, targetRow), 0) == 0:
                newBlockRect = pygame.Rect(targetCol * TILE_SIZE, targetRow * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                if not playerRect.colliderect(newBlockRect):
                    state["world"][(targetCol, targetRow)] = state["selectedBlock"]
                
        for row in range(WORLD_HEIGHT):
            for col in range(playerCol - 12, playerCol + 13):
                tile = state["world"].get((col, row), 0)
                if tile != 0:
                    pygame.draw.rect(screen, BLOCK_COLORS[tile], (col * TILE_SIZE - camX, row * TILE_SIZE - camY, TILE_SIZE, TILE_SIZE))
                    blockRect = (col * TILE_SIZE - camX, row * TILE_SIZE - camY, TILE_SIZE, TILE_SIZE)
                    if tile == 1:  # Grass
                        pygame.draw.rect(screen, BLOCK_COLORS[2], blockRect)
                        pygame.draw.rect(screen, BLOCK_COLORS[1], (col * TILE_SIZE - camX, row * TILE_SIZE - camY, TILE_SIZE, 10))
        pygame.draw.rect(screen, (255, 255, 255), (targetCol * TILE_SIZE - camX, targetRow * TILE_SIZE - camY, TILE_SIZE, TILE_SIZE), 2)

        pygame.draw.rect(screen, (0, 170, 170), (state["playerX"] - PLAYER_SIZE // 2 - camX, state["playerY"] - PLAYER_SIZE // 2 - camY, PLAYER_SIZE, PLAYER_SIZE))

        # Draw Inventory
        hotbarBlocks = list(range(1, len(BLOCK_COLORS) + 1))
        startX = WIDTH // 2 - (len(hotbarBlocks) * 45) // 2
        for i, blockId in enumerate(hotbarBlocks):
            slotRect = (startX + i * 45, HEIGHT - 50, 36, 36)
            pygame.draw.rect(screen, BLOCK_COLORS[blockId], slotRect)
            borderColor = (255, 255, 0) if state["selectedBlock"] == blockId else (40, 40, 40)
            pygame.draw.rect(screen, borderColor, slotRect, 3 if state["selectedBlock"] == blockId else 1)
        pygame.display.flip()
        await asyncio.sleep(0)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    try:
        asyncio.get_running_loop()
        asyncio.create_task(runGame())
    except RuntimeError:
        asyncio.run(runGame())
