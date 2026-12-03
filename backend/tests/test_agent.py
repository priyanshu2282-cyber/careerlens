import json
import pytest
from app.agents.loop import Tool, run_loop, AgentError
from app.schemas.chat import JobArgs, NoArgs, SearchArgs


def call(name, args='{}'):
    return {'content': None, 'tool_calls': [{'id': 'call_1', 'type': 'function',
            'function': {'name': name, 'arguments': args}}]}


def test_real_dispatch_protocol_and_sources():
    seen = []
    def execute(args):
        seen.append(args.job_id)
        return {'jobs': [{'id': args.job_id, 'title': 'Test job', 'apply_url': 'https://example.com/job'}]}
    def complete(messages, definitions):
        if messages[-1]['role'] != 'tool':
            assert definitions[0]['function']['name'] == 'get_job'
            return call('get_job', '{"job_id": 7}')
        assert messages[-1]['tool_call_id'] == 'call_1'
        assert json.loads(messages[-1]['content'])['jobs'][0]['id'] == 7
        return {'content': 'See [job:7]'}
    result = run_loop([{'role': 'user', 'content': 'show job 7'}], {'get_job': Tool('read', JobArgs, execute)}, complete)
    assert seen == [7]
    assert result['sources'][0]['id'] == 7
    assert result['tools_used'] == [{'name': 'get_job', 'success': True}]


@pytest.mark.parametrize('name,args', [('delete_user','{}'), ('get_job','{"job_id": -1}'), ('get_job','{"job_id": 1, "user_id": 99}')])
def test_forbidden_or_invalid_calls_not_executed(name, args):
    def complete(messages, definitions):
        if messages[-1]['role'] != 'tool':
            return call(name,args)
        assert 'error' in json.loads(messages[-1]['content'])
        return {'content':'Cannot do that'}
    def forbidden(_):
        pytest.fail('Tool should not execute')
    result = run_loop([{'role':'user','content':'test'}], {'get_job':Tool('read',JobArgs,forbidden)}, complete)
    assert not result['tools_used'][0]['success']


def test_budget_stops_loop():
    with pytest.raises(AgentError):
        run_loop([], {'profile':Tool('profile',NoArgs,lambda a: {})}, lambda m,t: call('profile'), max_rounds=2)


def test_history_forwarded_and_live_default():
    history = [{'role':'user','content':'Python jobs'}, {'role':'assistant','content':'Options'}, {'role':'user','content':'Remote only'}]
    def complete(messages, tools):
        assert messages == history
        return {'content':'Please specify region'}
    assert run_loop(history, {}, complete)['answer']
    assert SearchArgs(query='python').live_only is True
