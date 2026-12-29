import spacy
from warrant import *
nlp=spacy.load('en_core_web_sm',disable=['ner'])
def f(x):return event_frames(nlp(x))
C=f('Company A approved the merger.')
cases=[
 ('Company A approved the merger.',[1,1,1]),
 ('Company B approved the merger.',[1,0,0]),
 ('The merger was approved by Company A.',[1,1,1]),
 ('Company A rejected the merger.',[0,0,0]),
 ('Company A did not approve the merger.',[1,1,0]),
 ('Company A might approve the merger.',[1,1,0]),
 ('It is confirmed that Company A approved the merger.',[1,1,1]),
 ('It is not confirmed that Company A approved the merger.',[1,1,0]),
 ('It is alleged that Company A approved the merger.',[1,1,0]),
 ('Company A and the merger.',[0,0,0]),
 ('If the board agreed, Company A approved the merger.',[1,1,0]),
 ('Company A approved the budget. Company B approved the merger.',[1,0,0]),
]
for x,g in cases:
 p=gates(f(x),C);assert p==g,(x,p,g)
print(len(cases),'frozen structural controls pass')
