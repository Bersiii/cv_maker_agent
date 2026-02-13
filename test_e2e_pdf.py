#!/usr/bin/env python3
"""E2E test: session -> draft -> PDF export, all inside the container."""
import asyncio
import json
import sys
import os

sys.path.insert(0, '/app')
os.chdir('/app')

from src.services.session_manager import session_manager
from src.features.cv.orchestrator import CVAgent
from src.services.pdf_service import pdf_service

async def test():
    # Create session
    sid = session_manager.create_session(
        user_id='test', session_type='cv',
        profile_context={
            'name': 'Abebe Tekle', 'phone': '+251911123456',
            'email': 'abebe@google.com',
            'linkedin_url': 'https://linkedin.com/in/abetekle', 'linkedin_user': 'abetekle',
            'github_url': 'https://github.com/abetekle', 'github_user': 'abetekle',
            'skills': ['Python', 'FastAPI', 'Docker', 'Kubernetes'],
            'experience': '5y SWE Google Cloud. Led 8 engineers.',
            'education': 'BSc CS AAU 2019.'
        }
    )
    print(f'Session: {sid}')

    # Run agent
    agent = CVAgent()
    session = session_manager.get_session(sid)
    state = {
        'messages': [{'role': 'user', 'content': 'Draft my CV now. Use only provided info. No embellishment.'}],
        'profile_context': session['profile_context'],
        'current_draft': None,
        'status': 'discovery',
        'user_feedback': None
    }
    result = await agent.graph.ainvoke(state)
    
    result_status = result.get('status', 'unknown')
    draft_str = result.get('current_draft')
    print(f'Status: {result_status}')
    print(f'Has Draft: {draft_str is not None}')

    if draft_str:
        draft = json.loads(draft_str)
        print(f'Draft keys: {list(draft.keys())}')
        print(f'Draft JSON length: {len(draft_str)}')

        # Save the draft JSON
        with open('/tmp/e2e_draft.json', 'w') as f:
            json.dump(draft, f, indent=2)
        print('Draft saved to /tmp/e2e_draft.json')

        # Try PDF generation
        try:
            pdf_bytes = pdf_service.generate_pdf_bytes(draft)
            print(f'PDF SUCCESS: {len(pdf_bytes)} bytes')
            with open('/tmp/e2e_cv.pdf', 'wb') as f:
                f.write(pdf_bytes)
            print('PDF saved to /tmp/e2e_cv.pdf')
        except Exception as e:
            print(f'PDF FAIL: {type(e).__name__}: {e}')
            # Save rendered tex for debugging
            try:
                safe_data = pdf_service.sanitize_data(draft)
                template = pdf_service.jinja_env.get_template('jakes_resume.tex.j2')
                rendered = template.render(**safe_data)
                with open('/tmp/debug_resume.tex', 'w') as f:
                    f.write(rendered)
                print('Rendered .tex saved to /tmp/debug_resume.tex')
            except Exception as tex_err:
                print(f'TEX RENDER ERR: {tex_err}')
    else:
        print('No draft produced - agent likely still in discovery mode')

asyncio.run(test())
