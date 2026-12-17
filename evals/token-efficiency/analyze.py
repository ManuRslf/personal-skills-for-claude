"""Summarise headless Claude Code stream-json runs. Usage: python3 -I analyze.py <raw_dir> [run_id ...]"""
import collections, glob, json, os, sys

def summarise(path):
    rid = os.path.basename(path)[:-6]
    tools, reads, skills, result, seen = collections.Counter(), collections.Counter(), [], {}, set()
    tool_result_chars = subagents = 0
    api = collections.Counter()  # API message id -> tool calls in it
    ctx = 0  # prompt tokens summed over API calls (what each round trip re-sends)
    for line in open(path, encoding='utf-8'):
        try: ev = json.loads(line)
        except ValueError: continue
        if ev.get('type') == 'assistant':
            msg = ev.get('message', {}); mid = msg.get('id')
            if mid not in api:
                u = msg.get('usage', {}); api[mid] += 0
                ctx += u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('cache_read_input_tokens', 0)
            for c in msg.get('content', []):
                if c.get('type') != 'tool_use' or c.get('id') in seen: continue
                seen.add(c.get('id')); name = c.get('name'); inp = c.get('input', {})
                tools[name] += 1; api[mid] += 1
                if name == 'Read': reads[(inp.get('file_path'), inp.get('offset'), inp.get('limit'))] += 1
                if name == 'Skill': skills.append(inp.get('skill'))
                if name in ('Agent', 'Task'): subagents += 1
        elif ev.get('type') == 'user':
            for c in ev.get('message', {}).get('content', []) if isinstance(ev.get('message', {}).get('content'), list) else []:
                if c.get('type') == 'tool_result':
                    body = c.get('content')
                    tool_result_chars += len(body) if isinstance(body, str) else sum(len(b.get('text', '')) for b in body or [] if isinstance(b, dict))
        elif ev.get('type') == 'result':
            result = ev
    mu = result.get('modelUsage', {})
    tok = lambda k: sum(m.get(k, 0) for m in mu.values())
    base = os.path.join(os.path.dirname(path), rid)
    checks = open(base + '.checks').read().split('\n') if os.path.exists(base + '.checks') else []
    patch = open(base + '.patch').read() if os.path.exists(base + '.patch') else ''
    return {
        'run': rid, 'cost_usd': round(result.get('total_cost_usd', 0), 3), 'turns': result.get('num_turns'),
        'in_fresh': tok('inputTokens'), 'in_cache_write': tok('cacheCreationInputTokens'),
        'in_cache_read': tok('cacheReadInputTokens'), 'out': tok('outputTokens'),
        'api_calls': len(api), 'multi_tool_msgs': sum(1 for n in api.values() if n > 1), 'sum_ctx': ctx,
        'tool_calls': sum(tools.values()), 'by_tool': dict(tools.most_common()),
        'reads': sum(reads.values()), 're_reads': sum(n - 1 for n in reads.values() if n > 1),
        'tool_result_chars': tool_result_chars, 'subagents': subagents, 'skills': skills,
        'answer_chars': len(result.get('result') or ''), 'secs': open(base + '.secs').read().strip() if os.path.exists(base + '.secs') else '?',
        'checks': ' '.join(c.split()[1] for c in checks if c), 'files_changed': patch.count('\ndiff --git') + patch.startswith('diff --git'),
        'stop': result.get('subtype'),
    }

def calls(path):
    """Yield (tool, short input, result chars) per tool call, in order."""
    pending, out = {}, []
    for line in open(path, encoding='utf-8'):
        try: ev = json.loads(line)
        except ValueError: continue
        content = ev.get('message', {}).get('content')
        if not isinstance(content, list): continue
        for c in content:
            if c.get('type') == 'tool_use':
                inp = c.get('input', {})
                short = inp.get('command') or inp.get('file_path') or inp.get('pattern') or inp.get('skill') or json.dumps(inp)[:120]
                pending[c['id']] = len(out); out.append([c.get('name'), short.replace('\n', ' ⏎ ')[:220], 0])
            elif c.get('type') == 'tool_result' and c.get('tool_use_id') in pending:
                body = c.get('content')
                out[pending[c['tool_use_id']]][2] = len(body) if isinstance(body, str) else sum(len(b.get('text', '')) for b in body or [] if isinstance(b, dict))
    return out

if __name__ == "__main__" and sys.argv[1] == "--calls":
    for p in sys.argv[2:]:
        print("==", p)
        for n, s, r in calls(p): print(f"{r:>6}  {n:5} {s}")
    sys.exit()
if __name__ == "__main__":
    raw = sys.argv[1]; ids = sys.argv[2:]
    paths = [os.path.join(raw, i + '.jsonl') for i in ids] if ids else sorted(glob.glob(os.path.join(raw, '*.jsonl')))
    for p in paths: print(json.dumps(summarise(p), ensure_ascii=False))
