# pmv: written by a free AI (groq / openai/gpt-oss-120b) via factory/ai_writer.py. Same rules as ops/scheduled_tasks/refill.md.
import importlib.util, os
_s = importlib.util.spec_from_file_location("h", os.path.join(os.path.dirname(__file__), "..", "_topic_helpers.py")); _h = importlib.util.module_from_spec(_s); _s.loader.exec_module(_h)
duo, toon, chat, lst, car, tip, quiz, contact, S, C, T, topics = _h.duo, _h.toon, _h.chat, _h.lst, _h.car, _h.tip, _h.quiz, _h.contact, _h.S, _h.C, _h.T, _h.topics
desk = _h.desk

duo('pvd002', 'sculptor_potter', 'B', 'gulfoffice', 'ശില്പിക്ക് PM വിശ്വകർമ്മ ലോൺ കിട്ടുമോ?', [('A', 'wide', 'ആസിഫേ, PM വിശ്വകർമ്മ – ലോൺ വിവരങ്ങൾ'), ('V', 'V', 'ഷഹാനേ, സ്ക്കൾപ്പർക്ക് 1\u202fലക്ഷം, 5% പലിശ, 2\u202fലക്ഷം വരെ'), ('A', 'A', 'എന്റെ സഹോദരന് ഗൾഫിൽ സ്റ്റോർ തുടങ്ങാൻ ആഗ്രഹം'), ('V', 'wide', 'കോമൺ സർവീസ് സെന്ററിൽ രജിസ്ടർ ചെയ്തു, ഡിജിറ്റൽ പേയ്മെന്റ് ഇൻസെന്റീവ്'), ('V', 'V', 'പിന്നീട് 5% പലിശയോടെ, ഉറപ്പുള്ള ലോൺ ലഭിക്കും'), ('A', 'wide', 'രാജുവിന് ഇപ്പോൾ വിവരങ്ങൾ അയച്ച്, അപേക്ഷിക്കാം')],
 'രാജു, ഗൾഫിലെ ഷോപ്പ് ഉടമ\nലോൺ\u202fആവശ്യമാണ്', topics.CTAS['pmv'][1], theme='crm',
 cap_ml='PM വിശ്വകർമ്മ ലോൺ ശില്പികള്ക്കായി, കുറഞ്ഞ പലിശ, ഉറപ്പില്ലാത്ത സുരക്ഷ. രാജുവിനോട് അയക്കൂ',
 cap_en='PM Vishwakarma loan for sculptors, low interest, no collateral. Send it to Raj',
 cap_mg='PM Vishwakarma loan sculptor-ine, low interest, collateral illa. Raj-ine send cheyy')
