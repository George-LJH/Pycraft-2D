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
WORLD_HEIGHT = 150
REACH_TILES = 5
TILE_SIZE = 40
ITEMS_PER_PAGE = 3
HELD_SIZE = 24
BLOCK_COLORS = {
1: (76, 153, 0),  # Grass
2: (134, 96, 67),  # Dirt
3: (115, 115, 115),  # Stone
4: (45, 45, 45),  # Bedrock
5: (101, 67, 33),  # Wood
6: (34, 120, 34),  # Leaves
7: (194, 155, 97), # Planks
8: (140, 100, 50), # Sticks
9: (30, 30, 30),  # Coal
10: (216, 175, 147),  # Iron
11: (93, 236, 245),  # Diamond
12: (160, 110, 60), # Crafting Table
13: (150, 115, 70), # Wood
14: (130, 130, 130), # Stone
15: (215, 215, 215), # Iron
16: (80, 230, 240), # Diamond Ore
17: (93, 236, 245), # Diamond
18: (100, 100, 100), # Furnance
19: (255, 255, 255), # Iron Ingot
}
ITEM_NAMES = {
    1: "Grass",
    2: "Dirt",
    3: "Stone",
    5: "Wood",
    6: "Leaves",
    7: "Planks",
    8: "Sticks",
    9: "Coal",
    10: "Iron",
    11: "Diamond",
    12: "Crafting Table",
    13: "Wooden Pickaxe",
    14: "Stone Pickaxe",
    15: "Iron Pickaxe",
    16: "Diamond Pickaxe",
    17: "Diamond",
    18: "Furnace",
    19: "Iron Ingot",
}
BASE_PATH = "assets/"
TEXTURE_FILES = {
    1: f"{BASE_PATH}grass_block_side.png",
    2: f"{BASE_PATH}dirt.png",
    3: f"{BASE_PATH}stone.png",
    4: f"{BASE_PATH}bedrock.png",
    5: f"{BASE_PATH}oak_log.png",
    6: f"{BASE_PATH}oak_leaves.png",
    7: f"{BASE_PATH}oak_planks.png",
    8: f"{BASE_PATH}stick.png",
    9: f"{BASE_PATH}coal_ore.png",
    10: f"{BASE_PATH}iron_ore.png",
    11: f"{BASE_PATH}diamond_ore.png",
    12: f"{BASE_PATH}crafting_table.png",
    13: f"{BASE_PATH}wooden_pickaxe.png",
    14: f"{BASE_PATH}stone_pickaxe.png",
    15: f"{BASE_PATH}iron_pickaxe.png",
    16: f"{BASE_PATH}diamond_pickaxe.png",
    17: f"{BASE_PATH}diamond.png",
    18: f"{BASE_PATH}furnace.png",
    19: f"{BASE_PATH}iron_ingot.png",
}
PASSED_TILES = {0, 5, 6}  # Air, Wood, Leaves
UNBREAKABLE_BLOCKS = {0, 4}  # Bedrock
NOT_PLACEABLE_BLOCKS = {8, 13, 14, 15, 16, 17, 19}  # Sticks, Pickaxes, Diamonds, Iron Ingot
RECIPES = [

    # Crafting Table Optional

    (7, 4, {5: 1}, False),  # 1 Wood -> 4 Planks
    (8, 4, {7: 2}, False),  # 2 Planks -> 4 Sticks
    (12, 1, {7: 4}, False), # 4 Planks -> 1 Crafting Table

    # Requires Crafting Table

    (13, 1, {7: 3, 8: 2}, True), # Wooden Pickaxe
    (14, 1, {3: 3, 8: 2}, True), # Stone Pickaxe
    (15, 1, {19: 3, 8: 2}, True), # Iron Pickaxe
    (16, 1, {17: 3, 8: 2}, True), # Diamond Pickaxe
    (18, 1, {3: 8}, True), # Furnace
]
BLOCK_HARDNESS = {
    1: 0.4,  # Grass
    2: 0.4,  # Dirt
    5: 0.8,  # Wood
    6: 0.2,  # Leaves
    7: 0.6,  # Planks
    12: 0.8, # Crafting Table
    3: 1.5,  # Stone
    9: 2.0,  # Coal
    10: 2.5, # Iron
    11: 3.5, # Diamond
    18: 1.5, # Furnace
    19: 1.5, # Iron Ingot
}
PICKAXE_SPEED = {
    13: 2.0,  # Wooden Pickaxe
    14: 3.5,  # Stone Pickaxe
    15: 5.0,  # Iron Pickaxe
    16: 8.0,  # Diamond Pickaxe
}
MIN_PICKAXE_LEVEL = {
    3: 13,  # Stone requires Wooden Pickaxe
    9: 13,  # Coal requires Wooden Pickaxe
    10: 14, # Iron requires Stone Pickaxe
    11: 15, # Diamond requires Iron Pickaxe
    18: 13, # Furnace requires Wooden Pickaxe 
}
TOOL_DURABILITY = {
    13: 59,  # Wooden Pickaxe
    14: 131, # Stone Pickaxe
    15: 250, # Iron Pickaxe
    16: 1561, # Diamond Pickaxe
}
BLOCK_REPLACEMENT = {
    1: 2,  # Grass -> Dirt
    11: 17, # Diamond Ore -> Stone
}
SMELT_RECIPES = {
    10: 19, # Iron Ore -> Iron Ingot
}
FUEL_VAL = {
    9: 4.0,  # Coal
    5: 1.5,  # Wood
    7: 1.0,  # Planks
    8: 0.5,  # Sticks
}

MAX_STACK = 64
INV_SLOT = 36

def countItem(inv, itemId):
    return sum(s["count"] for s in inv if s and s["id"] == itemId)
def addItem(inv, itemId, amount=1):
    maxStack = 1 if itemId in TOOL_DURABILITY else MAX_STACK
    for s in inv:
        if s and s["id"] == itemId and s["count"] < maxStack:
            space = min(amount, maxStack - s["count"])
            s["count"] += space
            amount -= space
            if amount <= 0:
                return True
    for i in range(len(inv)):
        if inv[i] is None:
            take = min(amount, maxStack)
            item = {"id": itemId, "count": take}
            if itemId in TOOL_DURABILITY:
                item["durability"] = TOOL_DURABILITY[itemId]
            inv[i] = item
            amount -= take
            if amount <= 0:
                return True
    return amount <= 0
def remItem(inv, itemId, amount=1):
    for i in range(len(inv) -1, -1, -1):
        s = inv[i]
        if s and s["id"] == itemId:
            take = min(amount, s["count"])
            s["count"] -= take
            amount -= take
            if s["count"] <= 0:
                inv[i] = None
            if amount <= 0:
                return
def getInvSlotRect(idx):
    startX = WIDTH // 2 - (9 * 45) // 2
    if idx < 9:
        return pygame.Rect(startX + idx * 45, HEIGHT - 50, 36, 36)
    row, col = ((idx - 9) // 9, (idx - 9) % 9)
    return pygame.Rect(startX + col * 45, HEIGHT // 2 + 40 + row * 42, 36, 36)
def generateCol(state, col):
    if col in state["generatedCols"]:
        return
    state["generatedCols"].add(col)
    s = state["seed"]
    surfaceRow = int(20 + math.sin((col + s) * 0.15) * 3 + math.sin((col + s) * 0.05) * 4 + math.sin((col + s) * 0.017) * 5)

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
            bigCave = math.sin((col + s) * 0.08 + math.cos((row + s) * 0.09))
            detail = (math.sin((col - row + s) * 0.19) + math.cos((col + row + s) * 0.17)) * 0.4
            if row <= surfaceRow + dirtDepth + 4 or (bigCave + detail) < 0.85:
                state["world"][(col, row)] = 3  # Air (Cave)
    for row in range(surfaceRow + dirtDepth + 1, WORLD_HEIGHT - 1):
        if state["world"].get((col, row)) == 3:
            roll = rng.random()
            oreId = None
            if row > WORLD_HEIGHT - 25 and roll < 0.008:
                oreId = 11  # Diamond
            elif row > 45 and roll < 0.02:
                oreId = 10  # Iron
            elif roll < 0.035:
                oreId = 9  # Coal
            if oreId:
                vc, vr = col, row
                for _ in range(rng.randint(3, 6)):
                    if state["world"].get((vc, vr)) == 3:
                        state["world"][(vc, vr)] = oreId
                    vc += rng.randint(-1, 1)
                    vr += rng.randint(-1, 1)
    hasNearbyTree = any(
        state["world"].get((c, r)) in (5,6)
        for c in range(col - 3, col + 4)
        for r in range(surfaceRow - 8, surfaceRow + 1)
    )
    if rng.random() < 0.12 and not hasNearbyTree:
        
        treeHeight = rng.randint(3, 5)
        for h in range(1, treeHeight + 1):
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
        "craftingOpen": False,
        "usingTable": False,
        "selectedSlot": 0,
        "heldItem": None,
        "inventory": [None] * INV_SLOT,
        "craftPage": 0,
        "miningTarget": None,
        "miningProgress": 0.0,
        "furnaces": {},
        "openFurnace": None,
    }
    for col in range(-25, 25):
        generateCol(state, col)
    return state

def drawDuribility(screen, slot, rect):
    if not slot or "durability" not in slot:
        return
    maxDur = TOOL_DURABILITY[slot["id"]]
    if slot["durability"] >= maxDur:
        return
    progress = slot["durability"] / maxDur
    barColor = (0, 220, 0) if progress > 0.5 else (220, 220, 0) if progress > 0.25 else (220, 40, 40)
    pygame.draw.rect(screen, (20, 20, 20), (rect.x + 3, rect.y + 30, 30, 3))
    pygame.draw.rect(screen, barColor, (rect.x + 3, rect.y + 30, 30 * progress, 3))

        
    

async def runGame():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    try:
        # pyrefly: ignore[missing-import]
        import js
        js.document.addEventListener("contextmenu", js.eval("(e) => e.preventDefault()"))
    except Exception:
        pass
    pygame.display.set_caption("PyCraft 2D")
    # Font
    sysFont = pygame.font.SysFont(None, 20)
    # Clock
    clock = pygame.time.Clock()
    tileTextures, slotTextures = {}, {}
    # True = Load Textures, False = Use Colors
    if True:
        for itemId, path in TEXTURE_FILES.items():
            try:
                img = pygame.image.load(path).convert_alpha()
                if itemId == 6:
                    img.fill((60, 160, 40, 255), special_flags=pygame.BLEND_RGBA_MULT)
                tileTextures[itemId] = pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
                slotTextures[itemId] = pygame.transform.scale(img, (36, 36))
            except Exception:
                pass
    crackedTextures = []
    for i in range(10):
        try:
            img = pygame.image.load(f"{BASE_PATH}destroy_stage_{i}.png").convert_alpha()
            crackedTextures.append(pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE)))
        except Exception:
            pass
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
                elif event.key == pygame.K_e:
                    state["openFurnace"] = None
                    state["craftPage"] = 0
                    if state["craftingOpen"] and state["heldItem"]:
                        addItem(state["inventory"], state["heldItem"]["id"], state["heldItem"]["count"])
                        state["heldItem"] = None
                    state["usingTable"] = False
                    state["craftingOpen"] = not state["craftingOpen"]
                elif pygame.K_1 <= event.key <= pygame.K_9:
                    state["selectedSlot"] = event.key - pygame.K_1

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and state["craftingOpen"]:
                visibleRecipes = [r for r in RECIPES if state["usingTable"] or not r[3]]
                pageRecipes = visibleRecipes[state["craftPage"] * ITEMS_PER_PAGE:(state["craftPage"] + 1) * ITEMS_PER_PAGE]
                boxX, boxY = WIDTH // 2 - 215, HEIGHT // 2 - 150
                PREV_BTN = pygame.Rect(boxX + 335, boxY + 10, 32, 24)
                NEXT_BTN = pygame.Rect(boxX + 380, boxY + 10, 32, 24)
                maxPage = max(0, (len(visibleRecipes) - 1) // ITEMS_PER_PAGE)
                if PREV_BTN.collidepoint(event.pos) and state["craftPage"] > 0:
                    state["craftPage"] -= 1
                elif NEXT_BTN.collidepoint(event.pos) and state["craftPage"] < maxPage:
                    state["craftPage"] += 1

                for idx, (outId, outAmt, reqs, needsTable) in enumerate(pageRecipes):
                    btnRect = pygame.Rect(boxX + 15, boxY + 45 + idx * 45, 400, 36)
                    if btnRect.collidepoint(event.pos):
                        if all(countItem(state["inventory"], reqId) >= reqAmt for reqId, reqAmt in reqs.items()):
                            for reqId, reqAmt in reqs.items():
                                remItem(state["inventory"], reqId, reqAmt)

                            addItem(state["inventory"], outId, outAmt)
                for idx in range(INV_SLOT):
                    if getInvSlotRect(idx).collidepoint(event.pos):
                        clicked = state["inventory"][idx]
                        held = state["heldItem"]
                        if held and clicked and held["id"] == clicked["id"] and held["id"] not in TOOL_DURABILITY:
                            space = min(held["count"], MAX_STACK - clicked["count"])
                            clicked["count"] += space
                            held["count"] -= space
                            if held["count"] <= 0:
                                state["heldItem"] = None
                        else:
                            state["heldItem"], state["inventory"][idx] = clicked, held
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and not state["craftingOpen"]: # Right Click
                camX = state["playerX"] - WIDTH // 2
                camY = state["playerY"] - HEIGHT // 2
                tCol = int((event.pos[0] + camX) // TILE_SIZE)
                tRow = int((event.pos[1] + camY) // TILE_SIZE)
                pCol = int(state["playerX"] // TILE_SIZE)
                pRow = int(state["playerY"] // TILE_SIZE)
                pRect = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
                pRect.center = (state["playerX"], state["playerY"])
                if math.hypot(tCol - pCol, tRow - pRow) <= REACH_TILES:
                    clickedTile = state["world"].get((tCol, tRow), 0)
                    if clickedTile == 12:  # Crafting Table
                        state["craftPage"] = 0
                        state["craftingOpen"] = True
                        state["usingTable"] = True
                    elif clickedTile == 18:  # Furnace
                        state["openFurnace"] = (tCol, tRow)
                        state["craftingOpen"] = True
                        state["usingTable"] = False
                        state["furnaces"].setdefault((tCol, tRow), {"input": None, "fuel": None, "output": None, "burnTime": 0.0, "maxBurn": 1.0, "smeltTime": 0.0})
                    else:
                        slot = state["inventory"][state["selectedSlot"]]
                        newBlockRect = pygame.Rect(tCol * TILE_SIZE, tRow * TILE_SIZE, TILE_SIZE, TILE_SIZE)
                        if (
                            slot
                            and slot["id"] not in NOT_PLACEABLE_BLOCKS
                            and state["world"].get((tCol, tRow), 0) == 0
                            and not pRect.colliderect(newBlockRect)
                        ):
                            state["world"][(tCol, tRow)] = slot["id"]
                            slot["count"] -= 1
                            if slot["count"] <= 0:
                                state["inventory"][state["selectedSlot"]] = None
                    





        # PLAYER MOVEMENT
        keys = pygame.key.get_pressed()

        playerCol = int(state["playerX"] // TILE_SIZE)
        playerRow = int(state["playerY"] // TILE_SIZE)
        for col in range(playerCol - 25, playerCol + 25):
            generateCol(state, col)

        moveX = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        speed = PLAYER_SPEED * (SPRINT_MULTIPLIER if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 1)
        state["playerX"] += moveX * speed * dt

        playerRect = pygame.Rect(0, 0, PLAYER_SIZE, PLAYER_SIZE)
        playerRect.center = (state["playerX"], state["playerY"])
        playerRow = int(state["playerY"] // TILE_SIZE)
        for row in range(playerRow - 2, playerRow + 3):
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
        for row in range(playerRow - 2, playerRow + 3):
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
        playerRow = int(state["playerY"] // TILE_SIZE)
        # Draw World
        camX = state["playerX"] - WIDTH // 2
        camY = state["playerY"] - HEIGHT // 2
        mouseX, mouseY = pygame.mouse.get_pos()
        targetCol = int((mouseX + camX) // TILE_SIZE)
        targetRow = int((mouseY + camY) // TILE_SIZE)

        if not state["craftingOpen"]:
            reachDist = math.hypot(targetCol - playerCol, targetRow - playerRow)
            mouseButtons = pygame.mouse.get_pressed()
            if mouseButtons[0] and reachDist <= REACH_TILES:  # Left Click
                tile = state["world"].get((targetCol, targetRow), 0)
                if tile not in UNBREAKABLE_BLOCKS:
                    if (targetCol, targetRow) != state["miningTarget"]:
                        state["miningTarget"] = (targetCol, targetRow)
                        state["miningProgress"] = 0.0
                    curSlot = state["inventory"][state["selectedSlot"]]
                    heldId = curSlot["id"] if curSlot else 0
                    reqPickaxe = MIN_PICKAXE_LEVEL.get(tile, 0)
                    if reqPickaxe > 0:
                        miningSpeed = PICKAXE_SPEED.get(heldId, 0.25) if heldId >= reqPickaxe else 0.25
                    else:
                        miningSpeed = 1.0
                    state["miningProgress"] += miningSpeed * dt
                    if state["miningProgress"] >= BLOCK_HARDNESS.get(tile, 0.5):
                        state["miningProgress"] = 0.0
                        if heldId >= reqPickaxe:
                            drop = BLOCK_REPLACEMENT.get(tile, tile)
                            addItem(state["inventory"], drop, 1)
                        state["world"].pop((targetCol, targetRow), None)
                        if curSlot and "durability" in curSlot:
                            curSlot["durability"] -= 1
                            if curSlot["durability"] <= 0:
                                state["inventory"][state["selectedSlot"]] = None
            else:
                state["miningTarget"] = None
                state["miningProgress"] = 0.0



        for row in range(playerRow - 10, min(playerRow + 11, WORLD_HEIGHT)):
            for col in range(playerCol - 12, playerCol + 13):
                tile = state["world"].get((col, row), 0)
                if tile != 0:
                    pos = (col * TILE_SIZE - camX, row * TILE_SIZE - camY)
                    if tile in tileTextures:
                        screen.blit(tileTextures[tile], pos)
                    else:
                        pygame.draw.rect(screen, BLOCK_COLORS[tile], (*pos, TILE_SIZE, TILE_SIZE))

                        if tile == 1:  # Grass
                            pygame.draw.rect(screen, BLOCK_COLORS[2], (*pos, TILE_SIZE, TILE_SIZE ))
                            pygame.draw.rect(screen, BLOCK_COLORS[1], (*pos, TILE_SIZE, 10))
                if state["miningTarget"] == (col, row) and state["miningProgress"] > 0:
                    progress = min(0.99, state["miningProgress"] / BLOCK_HARDNESS.get(tile, 0.5))
                    if len(crackedTextures) == 10:
                        stage = int(progress * 10)
                        screen.blit(crackedTextures[stage], pos)
                    else:
                        shade = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                        shade.fill((0, 0, 0, int(progress * 160)))
                        screen.blit(shade, pos)

        # Draw Player
        pygame.draw.rect(screen, (0, 170, 170), (state["playerX"] - PLAYER_SIZE // 2 - camX, state["playerY"] - PLAYER_SIZE // 2 - camY, PLAYER_SIZE, PLAYER_SIZE))
        # Draw Player Item Held Small to the Right of player
        playerSlot = state["inventory"][state["selectedSlot"]]
        if playerSlot:
            itemId = playerSlot["id"]
            pos_x = state["playerX"] + PLAYER_SIZE // 2 - camX
            pos_y = state["playerY"] - PLAYER_SIZE // 2 - camY

            if itemId in slotTextures:
                small_texture = pygame.transform.scale(slotTextures[itemId], (HELD_SIZE, HELD_SIZE))
                screen.blit(small_texture, (pos_x, pos_y))
            else:
                pygame.draw.rect(screen, BLOCK_COLORS[itemId], (pos_x, pos_y, HELD_SIZE, HELD_SIZE))
        # Draw Hotbar
        startX = WIDTH // 2 - (9 * 45) // 2
        selSlot = state["inventory"][state["selectedSlot"]]
        if selSlot:
            nameSurf = sysFont.render(ITEM_NAMES.get(selSlot["id"], ""), True, (255, 255, 255))
            screen.blit(nameSurf, (WIDTH // 2 - nameSurf.get_width() // 2, HEIGHT - 72))

        for i in range(9):
            slotRect = (startX + i * 45, HEIGHT - 50, 36, 36)
            pygame.draw.rect(screen, (55, 55, 55), slotRect)
            slot = state["inventory"][i]
            if slot:
                itemId = slot["id"]
                if itemId in slotTextures:
                    screen.blit(slotTextures[itemId], (slotRect[0], slotRect[1]))
                else:
                    pygame.draw.rect(screen, BLOCK_COLORS[itemId], slotRect)
                if slot["count"] > 1:
                    countSurf = sysFont.render(str(slot["count"]), True, (255, 255, 255))
                    screen.blit(countSurf, (slotRect[0] + 4, slotRect[1] +18 ))
            borderColor = (255, 255, 0) if i == state["selectedSlot"] else (40, 40, 40)
            pygame.draw.rect(screen, borderColor, slotRect, 3 if i == state["selectedSlot"] else 1)
            drawDuribility(screen, slot, pygame.Rect(*slotRect))
        if state["craftingOpen"]:
            overlay = pygame.Surface((430, 380))
            overlay.set_alpha(220)
            overlay.fill((30, 30, 30))
            boxX, boxY = WIDTH // 2 - 215, HEIGHT // 2 - 150
            visibleRecipes = [r for r in RECIPES if state["usingTable"] or not r[3]]
            maxPage = max(0, (len(visibleRecipes) - 1) // ITEMS_PER_PAGE)
            prevBtn = pygame.Rect(boxX + 335, boxY + 10, 32, 24)
            nextBtn = pygame.Rect(boxX + 380, boxY + 10, 32, 24)
            screen.blit(overlay, (boxX, boxY))
            screen.blit(sysFont.render(f"{'Crafting Table' if state['usingTable'] else 'Crafting'} - Page {state['craftPage'] + 1}/{maxPage + 1}", True, (255, 255, 255)), (boxX + 15, boxY + 12))
            pygame.draw.rect(screen, (60, 110, 60) if state["craftPage"] > 0 else (70, 70, 70), prevBtn)
            pygame.draw.rect(screen, (60, 110, 60) if state["craftPage"] < maxPage else (70, 70, 70), nextBtn)
            screen.blit(sysFont.render("<", True, (255, 255, 255)), (prevBtn.x + 10, prevBtn.y + 5))
            screen.blit(sysFont.render(">", True, (255, 255, 255)), (nextBtn.x + 10, nextBtn.y + 5))

            for idx in range(9, INV_SLOT):
                sRect = getInvSlotRect(idx)
                pygame.draw.rect(screen, (55, 55, 55), sRect)
                pygame.draw.rect(screen, (90, 90, 90), sRect, 1)
                slot = state["inventory"][idx]
                if slot:
                    itemId = slot["id"]
                    if itemId in slotTextures:
                        screen.blit(slotTextures[itemId], sRect.topleft)
                    else:
                        pygame.draw.rect(screen, BLOCK_COLORS[itemId], sRect)
                    if slot["count"] > 1:
                        countSurf = sysFont.render(str(slot["count"]), True, (255, 255, 255))
                        screen.blit(countSurf, (sRect.x + 4, sRect.y + 18))
                drawDuribility(screen, slot, sRect)
            
            pageRecipes = visibleRecipes[state["craftPage"] * ITEMS_PER_PAGE:(state["craftPage"] + 1) * ITEMS_PER_PAGE]
            for idx, (outId, outAmt, reqs, needsTable) in enumerate(pageRecipes):
                btnRect = pygame.Rect(boxX + 15, boxY + 45 + idx * 45, 400, 36)
                canCraft = all(countItem(state["inventory"], reqId) >= reqAmt for reqId, reqAmt in reqs.items())
                pygame.draw.rect(screen, (60, 110, 60) if canCraft else (70, 70, 70), btnRect)
                reqText = ", ".join(f"{amt}x {ITEM_NAMES[reqId]}" for reqId, amt in reqs.items())
                label = f"{reqText} -> {outAmt}x {ITEM_NAMES[outId]}"
                screen.blit(sysFont.render(label, True, (255, 255, 255)), (btnRect.x + 10, btnRect.y + 10))
            if state["heldItem"]:
                heldRect = pygame.Rect(pygame.mouse.get_pos()[0] - 18, pygame.mouse.get_pos()[1] - 18, 36, 36)
                itemId = state["heldItem"]["id"]
                if itemId in slotTextures:
                    screen.blit(slotTextures[itemId], heldRect.topleft)
                else:
                    pygame.draw.rect(screen, BLOCK_COLORS[itemId], heldRect)
                if state["heldItem"]["count"] > 1:
                    countSurf = sysFont.render(str(state["heldItem"]["count"]), True, (255, 255, 255))
                    screen.blit(countSurf, (heldRect.x + 4, heldRect.y + 18))
                drawDuribility(screen, state["heldItem"], heldRect)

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
