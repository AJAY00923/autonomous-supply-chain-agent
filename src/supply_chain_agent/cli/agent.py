import argparse
from pathlib import Path
from supply_chain_agent.agent.planner import Planner
from supply_chain_agent.agent.store import OrderStore

def main():
    parser = argparse.ArgumentParser(description='Offline mock planning agent; no real orders')
    parser.add_argument('--db', default='data/orders.sqlite3')
    parser.add_argument('--data-dir', default='data/generated')
    sub = parser.add_subparsers(dest='command', required=True)
    plan = sub.add_parser('plan')
    plan.add_argument('--sku', required=True)
    plan.add_argument('--warehouse', required=True)
    sub.add_parser('orders')
    for action in ('approve', 'reject'):
        sub.add_parser(action).add_argument('order_id')
    args = parser.parse_args()
    store = OrderStore(Path(args.db))
    print('OFFLINE MOCK — simulated proposals only')
    if args.command == 'plan':
        print(Planner(Path(args.data_dir), store).plan(args.sku, args.warehouse).model_dump_json(indent=2))
    elif args.command == 'orders':
        import json
        print(json.dumps([o.model_dump(mode='json') for o in store.list()], indent=2))
    else:
        print(store.decide(args.order_id, args.command == 'approve').model_dump_json(indent=2))

if __name__ == '__main__':
    main()
