from main_v2 import make_bus_tour, AirBus, ticket_generator, make_board, pricing_algorithm, json_to_db
import random
import aiosqlite
import os
import asyncio

# FIX THIS SCHEDULER SHIT, LEARN ASYNCIO SCHEDULER
# THEN PUSH IT TO GITHUB AND DISCORD

async def birth():
    drivers = ["tom", "dick", "harry", "joe"]
    no_of_tickets = random.randint(10, 100)
    food_service = random.choice([True, False])

    obj = AirBus(no_of_tickets=no_of_tickets, drivers=drivers, food_service=food_service)
    await make_bus_tour(obj)
    conn = await aiosqlite.connect("bus_system.db")
    try:
        cursor = await conn.execute("select count(*) from bus_tours")
        fetch = await cursor.fetchone()
        limit = fetch[0]
        await ticket_generator(random.randint(1, limit))
        await make_board()
        await pricing_algorithm()
        await json_to_db()
        await conn.commit()
        await conn.close()
    except Exception as e:
        await conn.commit()
        await conn.close()
        print(f"shiiii, something went wrong: {e}")

async def death():
    data_loco = "board_data.json"
    if os.path.exists(data_loco):
        os.remove(data_loco)
    conn = await aiosqlite.connect("bus_system.db")
    cursor = await conn.execute("select ticket_id from current_board")
    fetch = await cursor.fetchall()
    id_list = [item[0] for item in fetch]
    await conn.execute("delete from current_board")

    for x in id_list:
        await conn.execute("delete from tickets where ticket_id = ?", (x,))
    await conn.commit()
    await conn.close()

async def main():
    while True:
        await birth()
        await asyncio.sleep(86_400)
        await death()

if __name__ == "__main__":
    asyncio.run(main())