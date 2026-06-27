from apscheduler.schedulers.blocking import BlockingScheduler
import random
import json

def miner():
    with open("population.json", "r") as file:
        pop_data = json.load(file)
    for x, y in pop_data.items():
        pop_data[x] += random.randint(1, 100)
    with open("population.json", "w") as thing:
        json.dump(pop_data, thing, indent=2)


scheduler = BlockingScheduler()
scheduler.add_job(miner, 'interval', hours=45)
scheduler.start()