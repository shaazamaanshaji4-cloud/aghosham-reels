# kla: written by a free AI (groq / openai/gpt-oss-120b) via factory/ai_writer.py. Same rules as ops/scheduled_tasks/refill.md.
import importlib.util, os
_s = importlib.util.spec_from_file_location("h", os.path.join(os.path.dirname(__file__), "..", "_topic_helpers.py")); _h = importlib.util.module_from_spec(_s); _s.loader.exec_module(_h)
duo, toon, chat, lst, car, tip, quiz, contact, S, C, T, topics = _h.duo, _h.toon, _h.chat, _h.lst, _h.car, _h.tip, _h.quiz, _h.contact, _h.S, _h.C, _h.T, _h.topics
desk = _h.desk

duo('lat003', 'painter', 'A', 'classroom', '3 കാര്യം: ലളിതകല അക്കാദമി ഗ്രാന്റ്', [('A', 'wide', 'ആദർശേ, ലളിതകല ഗ്രാന്റ് അപേക്ഷ'), ('V', 'V', 'നിമ്മീ, 1. പോർട്ട്ഫോളിയോ കഴിഞ്ഞ ആറുമാസത്തെ കൃതികൾ ഉൾപ്പെടുത്തുക.'), ('A', 'A', '2. നോട്ടീസിലെ ഫോർമാറ്റ് പാലിക്കണോ?'), ('V', 'wide', '3. അപേക്ഷാ തീയതിക്ക് മുൻപ് എല്ലാ രേഖകളും സമർപ്പിക്കുക.'), ('V', 'V', 'പട്ടിക മാറ്റം വരാൻ സാധ്യത; പുതുക്കി പരിശോധിക്കുക.'), ('A', 'wide', 'ഇന്ന് തന്നെ ഡോക്യുമെന്\u200dറ് ക്രമീകരിക്കും.')],
 'പോർട്ട്ഫോളിയോ പുതുക്കൂ\nഅവസരം പിടിക്കൂ', topics.CTAS['kla'][0], theme='tip',
 cap_ml='ലളിതകല അക്കാദമി ഗ്രാന്റിനുള്ള മൂന്ന് പ്രധാന കാര്യങ്ങൾ. നിങ്ങളുടെ പോർട്ട്ഫോളിയോ പുതുക്കി തയ്യാറാക്കൂ. കൂടുതൽ അറിയാൻ കമന്റ് ചെയ്യൂ.',
 cap_en='Three key points for the Lalithakala Akademi grant. Update your portfolio now. Comment for more.',
 cap_mg='Lalithakala Akademi grantinu moonu mukhya points. Portfolio update cheyyuka. Comment cheyyuka.')

