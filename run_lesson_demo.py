import json
import urllib.request

origin = "http://localhost:8000"

answers = {
    'step_1': '不成立，这是假想防卫的情形，客观上没有现实的不法侵害，属于事实认识错误',
    'step_2': '现场追回属于正当防卫，侵害仍在进行。第二天打伤不成立，属于事后报复。',
    'step_3': '反击侵害人是防卫行为，是合法的。误伤旁边的路人不是故意的，可以按紧急情况处理。',
    'step_4': '这是挑拨防卫，故意激怒对方然后反击，不成立防卫。互殴中一方停止后可成立防卫。',
    'step_5': '属于特殊防卫，针对严重危及人身安全的暴力犯罪，适用无限防卫权。',
}

def post(path, payload):
    req = urllib.request.Request(
        f"{origin}{path}",
        data=json.dumps(payload).encode('utf-8'),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode('utf-8'))

def get(path):
    with urllib.request.urlopen(f"{origin}{path}") as res:
        return json.loads(res.read().decode('utf-8'))

lesson = post("/api/lesson/load", {"video_id": "BV1mJ4m147PG", "platform": "bilibili"})
print(f"课程：{lesson['title']}  共 {lesson['total_steps']} 关\n")

session_id = "local_run_demo"

for step in lesson['steps']:
    print(f"--- {step['id']}：{step['title']} ---")
    print(f"💡 核心要点：{step['key_point']}")
    print(f"❓ 问题：{step['question']}\n")

    d = post("/api/lesson/quiz_submit", {
        "session_id": session_id,
        "lesson_id": lesson['lesson_id'],
        "step_id": step['id'],
        "answer": answers[step['id']],
        "current_time_sec": step['start_ms'] // 1000,
    })

    status = "✅ 通过" if d['passed'] else "❌ 未通过"
    print(f"{status} | 得分：{d['score']} | 命中 {d['matched_count']}/{d['required_count']} | 星星：{d['stars_earned']} | 第 {d['attempt_num']} 次")
    print(f"🐱 妙喵：{d['cat_message']}\n")
    if not d['passed'] and d.get('seek_to_ms'):
        print(f"⏪ 建议回跳：{d['seek_to_ms']} ms\n")

state = get(f"/api/lesson/state/{session_id}/{lesson['lesson_id']}")
g = state['gamification']
print(f"\n🏆 完成！累计星星：{g['total_stars']} | 小鱼干：{g['fish']} | 成长值：{g['growth']}")
