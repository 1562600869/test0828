#!/usr/bin/env python3
import argparse
import json
import os
from datetime import datetime
from pathlib import Path

DATA_FILE = Path.home() / ".backpack_travel.json"

TRAVEL_TYPES = ["国内", "亚洲", "欧洲", "美洲", "其他"]
EXPENSE_CATEGORIES = ["住宿", "交通", "餐饮", "门票", "购物", "其他"]


def load_data():
    if not DATA_FILE.exists():
        return {"travels": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_next_id(data):
    if not data["travels"]:
        return 1
    return max(t["id"] for t in data["travels"]) + 1


def find_travel(data, travel_id):
    for travel in data["travels"]:
        if travel["id"] == travel_id:
            return travel
    return None


def cmd_add(args):
    data = load_data()
    travel_id = get_next_id(data)
    
    try:
        start_date = datetime.strptime(args.start, "%Y-%m-%d")
        end_date = datetime.strptime(args.end, "%Y-%m-%d")
    except ValueError as e:
        print(f"日期格式错误: {e}")
        return
    
    if end_date <= start_date:
        print("结束日期必须晚于开始日期")
        return
    
    if args.type not in TRAVEL_TYPES:
        print(f"旅行类型必须是: {', '.join(TRAVEL_TYPES)}")
        return
    
    days = (end_date - start_date).days + 1
    
    travel = {
        "id": travel_id,
        "location": args.location,
        "start_date": args.start,
        "end_date": args.end,
        "country": args.country,
        "type": args.type,
        "days": days,
        "expenses": [],
        "diaries": []
    }
    
    data["travels"].append(travel)
    save_data(data)
    print(f"已添加旅行 #{travel_id}: {args.location} ({args.start} ~ {args.end}, {days}天)")


def cmd_expense(args):
    data = load_data()
    travel = find_travel(data, args.id)
    
    if not travel:
        print(f"找不到旅行 #{args.id}")
        return
    
    if args.category not in EXPENSE_CATEGORIES:
        print(f"费用分类必须是: {', '.join(EXPENSE_CATEGORIES)}")
        return
    
    if args.amount <= 0:
        print("费用金额必须是正整数")
        return
    
    amount_fen = int(round(args.amount * 100))
    
    expense = {
        "category": args.category,
        "amount": amount_fen,
        "notes": args.notes or ""
    }
    
    travel["expenses"].append(expense)
    save_data(data)
    print(f"已为旅行 #{args.id} 添加费用: {args.category} {args.amount}元")


def cmd_diary(args):
    data = load_data()
    travel = find_travel(data, args.id)
    
    if not travel:
        print(f"找不到旅行 #{args.id}")
        return
    
    try:
        diary_date = datetime.strptime(args.date, "%Y-%m-%d")
        start_date = datetime.strptime(travel["start_date"], "%Y-%m-%d")
        end_date = datetime.strptime(travel["end_date"], "%Y-%m-%d")
    except ValueError as e:
        print(f"日期格式错误: {e}")
        return
    
    if not (start_date <= diary_date <= end_date):
        print(f"日记日期必须在旅行期间内 ({travel['start_date']} ~ {travel['end_date']})")
        return
    
    diary = {
        "date": args.date,
        "content": args.content
    }
    
    travel["diaries"].append(diary)
    save_data(data)
    print(f"已为旅行 #{args.id} 添加日记: {args.date}")


def cmd_stats(args):
    data = load_data()
    travels = data["travels"]
    
    if not travels:
        print("还没有旅行记录")
        return
    
    total_travels = len(travels)
    total_days = sum(t["days"] for t in travels)
    
    total_expense_fen = 0
    for t in travels:
        total_expense_fen += sum(e["amount"] for e in t["expenses"])
    total_expense_yuan = total_expense_fen / 100
    
    country_count = {}
    for t in travels:
        country = t["country"]
        country_count[country] = country_count.get(country, 0) + 1
    
    most_country = max(country_count.items(), key=lambda x: x[1])[0]
    
    print(f"总旅行次数: {total_travels} 次")
    print(f"总旅行天数: {total_days} 天")
    print(f"总花费: {total_expense_yuan:.2f} 元")
    print(f"去过最多的国家: {most_country}")


def cmd_map(args):
    data = load_data()
    travels = data["travels"]
    
    if not travels:
        print("还没有旅行记录")
        return
    
    country_cities = {}
    for t in travels:
        country = t["country"]
        if country not in country_cities:
            country_cities[country] = set()
        country_cities[country].add(t["location"])
    
    for country, cities in sorted(country_cities.items()):
        print(f"{country}:")
        for city in sorted(cities):
            print(f"  - {city}")


def main():
    parser = argparse.ArgumentParser(description="背包客旅行记录工具")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    add_parser = subparsers.add_parser("add", help="添加旅行记录")
    add_parser.add_argument("location", help="旅行地点")
    add_parser.add_argument("--start", required=True, help="开始日期 YYYY-MM-DD")
    add_parser.add_argument("--end", required=True, help="结束日期 YYYY-MM-DD")
    add_parser.add_argument("--country", required=True, help="国家")
    add_parser.add_argument("--type", required=True, help=f"旅行类型: {', '.join(TRAVEL_TYPES)}")
    
    expense_parser = subparsers.add_parser("expense", help="记录费用")
    expense_parser.add_argument("id", type=int, help="旅行ID")
    expense_parser.add_argument("--category", required=True, help=f"费用分类: {', '.join(EXPENSE_CATEGORIES)}")
    expense_parser.add_argument("--amount", type=int, required=True, help="金额(元, 正整数)")
    expense_parser.add_argument("--notes", help="备注")
    
    diary_parser = subparsers.add_parser("diary", help="写游记")
    diary_parser.add_argument("id", type=int, help="旅行ID")
    diary_parser.add_argument("--date", required=True, help="日期 YYYY-MM-DD")
    diary_parser.add_argument("--content", required=True, help="游记内容")
    
    subparsers.add_parser("stats", help="统计信息")
    subparsers.add_parser("map", help="城市地图")
    
    args = parser.parse_args()
    
    if args.command == "add":
        cmd_add(args)
    elif args.command == "expense":
        cmd_expense(args)
    elif args.command == "diary":
        cmd_diary(args)
    elif args.command == "stats":
        cmd_stats(args)
    elif args.command == "map":
        cmd_map(args)


if __name__ == "__main__":
    main()
