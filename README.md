# ML: Event Simulator 🤖

> Simulation of [learning events](https://github.com/elimu-ai/model/blob/main/src/main/java/ai/elimu/model/v2/gson/analytics/LearningEventGson.java) and [assessment events](https://github.com/elimu-ai/model/blob/main/src/main/java/ai/elimu/model/v2/gson/analytics/AssessmentEventGson.java)

## Simulate `VideoLearningEvent`s

```python
pip install -r requirements.txt
python simulate-video-learning-events.py
```

## Simulate `LiteracyAssessmentEvent`s

Simulates `PHONEMIC_AWARENESS` assessments from `ai.elimu.soundcards` and `ai.elimu.visemes` for three students (with an average of 40%, 50% and 60% correct responses), and uploads the events to each language's server (`eng.elimu.ai`, `hin.elimu.ai`, etc.).

```python
pip install -r requirements.txt
python simulate-literacy-assessment-events.py
```

## Simulate `NumeracyAssessmentEvent`s

Simulates `ORAL_COUNTING` assessments from `ai.elimu.launcher` for three students (with an average of 40%, 50% and 60% correct responses), and uploads the events to each language's server (`eng.elimu.ai`, `hin.elimu.ai`, etc.).

```python
pip install -r requirements.txt
python simulate-numeracy-assessment-events.py
```

---

<p align="center">
  <img src="https://github.com/elimu-ai/webapp/blob/main/src/main/webapp/static/img/logo-text-256x78.png" />
</p>
<p align="center">
  elimu.ai - Free open-source learning software for out-of-school children 🚀✨
</p>
<p align="center">
  <a href="https://elimu.ai">Website 🌐</a>
  &nbsp;•&nbsp;
  <a href="https://github.com/elimu-ai/wiki#readme">Wiki 📃</a>
  &nbsp;•&nbsp;
  <a href="https://github.com/orgs/elimu-ai/projects?query=is%3Aopen">Projects 👩🏽‍💻</a>
  &nbsp;•&nbsp;
  <a href="https://github.com/elimu-ai/wiki/milestones">Milestones 🎯</a>
  &nbsp;•&nbsp;
  <a href="https://github.com/elimu-ai/wiki#open-source-community">Community 👋🏽</a>
  &nbsp;•&nbsp;
  <a href="https://www.drips.network/app/drip-lists/41305178594442616889778610143373288091511468151140966646158126636698">Support 💜</a>
</p>
