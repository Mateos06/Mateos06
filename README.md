<picture>
  <source media="(max-width: 600px)" srcset="assets/hero-mobile.svg">
  <img src="assets/hero.svg" width="100%" alt="Mateos Sharka, AI and machine learning engineer. Animation of SGD, momentum and Adam descending a toy loss surface.">
</picture>

<p align="center">
  <a href="https://mateossharka.me"><img src="assets/buttons/portfolio.svg" height="44" alt="View portfolio"></a>
  <a href="https://www.linkedin.com/in/mateos-sharka-31143a336/"><img src="assets/buttons/linkedin.svg" height="44" alt="Connect on LinkedIn"></a>
</p>

**Open to AI and ML internships, graduate positions and relevant full-time roles**, alongside my studies.

<table>
  <tr><td><b>Degree</b></td><td>BSc Artificial Intelligence, Metropolitan University of Tirana. Third year, GPA 8.9/10, graduating June 2027</td></tr>
  <tr><td><b>Specialization</b></td><td>Machine Learning, Holberton School Albania, on an AADF National Scholarship</td></tr>
  <tr><td><b>Research</b></td><td>Co-author of a <a href="#research">conference paper on AgroSmart</a>, abstract published at ICITTBT 2026</td></tr>
  <tr><td><b>Leading</b></td><td>Team Leader and Mentor, RoboTech robotics and AI teams</td></tr>
</table>

<p align="center">
  <a href="#selected-work">Selected work</a>&emsp;
  <a href="#research">Research</a>&emsp;
  <a href="#recognition">Recognition</a>&emsp;
  <a href="#toolbox">Toolbox</a>&emsp;
  <a href="#more-projects">More projects</a>
</p>

## Selected work

### EnergyShield AI

<a href="https://github.com/Mateos06/energyshield-ai"><img src="assets/projects/energyshield.svg" width="100%" alt="EnergyShield AI: a schematic of a consumption drop flagged for inspection."></a>

Electricity operators cannot inspect every meter. EnergyShield ranks suspicious consumption patterns so inspectors know where to look first, using weather and peer-group context. It keeps unsupervised anomaly signals separate from supervised fraud probabilities.

**My role:** solo developer of the analysis, feature engineering, models and role-based dashboards. **Finalist, JunctionX Tirana.**<br>
`Python` `scikit-learn` `pandas` `Streamlit` `Plotly`<br>
[Code](https://github.com/Mateos06/energyshield-ai) | [Live demo](https://energyshield-ai-fuzjf6jth8cgs3rhyefh9r.streamlit.app/)

### Graft

<a href="https://github.com/Blevis/Graft"><img src="assets/projects/graft.svg" width="100%" alt="Graft workflow: evidence, cited AI finding, human decision, follow-up."></a>

Onboarding software that traces every readiness decision to evidence and a named owner. The AI proposes, a person decides.

**My role (Team K):** built the AI agent panel and the Ask Graft chat interface, and integrated the agent APIs, execution traces and accept/dismiss workflow. **1st place, Engineering Albania Student Hackathon.**<br>
`React` `TypeScript` `FastAPI` `PostgreSQL` `Ollama`<br>
[Code](https://github.com/Blevis/Graft) | [Live demo](https://graft-560i.onrender.com/)

### White Lies: is the first-move advantage real?

<a href="https://blevis.github.io/White_Lies-Is_the_First-Move_Advantage_Real/"><img src="assets/projects/white-lies.svg" width="100%" alt="White scores 51.776 percent, 95 percent confidence interval 51.653 to 51.899."></a>

A statistical study of 836,070 games sampled from a scan of 97.5 million Lichess records. White's weighted expected score is **51.776% (95% CI 51.653 to 51.899)**. The effect is real in this sample and small.

**My role (shared study):** sampling-aware statistics, data validation, automated tests, the reproducible pipeline and the research website.<br>
`Python` `SciPy` `bootstrap` `Monte Carlo` `Benjamini–Hochberg`<br>
[Research site](https://blevis.github.io/White_Lies-Is_the_First-Move_Advantage_Real/) | [Code](https://github.com/Blevis/White_Lies-Is_the_First-Move_Advantage_Real)

### D.O.O.M.: Data Orchestration and Optimization Machine

<a href="https://github.com/Mateos06/D.O.O.M"><img src="assets/projects/doom.svg" width="100%" alt="Wine holdout macro F1: logistic regression 0.971, most-frequent baseline 0.187."></a>

Upload a CSV, ask a question in plain English, and get a reproducible model comparison against a baseline, with a report. In development, as a Holberton final project. On the Wine benchmark holdout, logistic regression reaches **0.971 macro F1 against 0.187** for the most-frequent baseline.

**My role (team of three):** the supervised and clustering engines, baseline comparisons, model charts, Model Arena and Cluster Explorer.<br>
`Python` `scikit-learn` `pandas` `Streamlit`<br>
[Code](https://github.com/Mateos06/D.O.O.M) | [Benchmarks](https://github.com/Mateos06/D.O.O.M/blob/main/docs/benchmarks.md)

## Research

### TEI-SNN: spiking neural networks for Albanian exchange rates

<a href="https://github.com/Mateos06/TEI-SNN-Albanian-FX-Benchmark"><img src="assets/research/tei-snn.svg" width="100%" alt="Five-step EUR/ALL mean absolute error: random walk 0.203, AR(2) 0.195, matched RNN 0.190, binary spiking 0.188, hybrid spiking 0.187."></a>

Do technical events, encoded as spikes, improve forecasts under matched conditions? On development folds the binary spiking model had **3.64% lower error than AR(2)** five observations ahead.

The result has limits, and they matter: rankings changed with fold, seed and horizon, a simple drift model beat both spiking networks in partial 2026, and the locked prospective test has not been scored.

**My role:** research contributor to the model and its event encodings, using walk-forward validation against recurrent and statistical baselines. I maintain the public repository.<br>
[Repository](https://github.com/Mateos06/TEI-SNN-Albanian-FX-Benchmark) | [Research report](https://github.com/Mateos06/TEI-SNN-Albanian-FX-Benchmark/blob/main/reports/v04/research_report.md) | [Dataset](https://doi.org/10.17632/3h3v4zty24.1)

### AgroSmart: AI and geospatial technology for agriculture

A co-authored conference paper on one platform for crop diagnosis, supplier sourcing and VAT refund processing, presented at the 6th ICITTBT, Tirana, 2026. I am also co-founder and AI developer of AgroSmart Albania.

<p>
  <a href="https://cit.edu.al/wp-content/uploads/2026/06/2026-Book-of-Abstract-isbn.pdf"><img src="assets/buttons/paper.svg" height="44" alt="Read the paper abstract, page 26 of the Book of Abstracts"></a>
  <a href="https://agrosmartalbania.com"><img src="assets/buttons/agrosmart.svg" height="44" alt="Visit AgroSmart"></a>
</p>

## Ask the model

<details>
<summary><b>How do you decide whether a model is any good?</b></summary>
<br>

```mermaid
flowchart LR
    Q[State the decision] --> S[Split the data<br>before looking]
    S --> B[Score a simple<br>baseline]
    B --> M[Train the model]
    M --> C{Beats the<br>baseline?}
    C -- No --> K[Keep the baseline]
    C -- Yes --> U[Report uncertainty<br>and failure cases]
```

</details>

<details>
<summary><b>Why do the three optimizers at the top take different paths?</b></summary>
<br>

All three start at the same point on the same curved valley and get 90 steps. The paths are computed, not drawn.

**SGD** steps in proportion to the current gradient, so it slows to a crawl where the valley floor is nearly flat. In this run it does not reach the minimum.

$$\theta_{t+1} = \theta_t - \eta \nabla L(\theta_t)$$

**Momentum** accumulates past gradients. It moves faster along the valley and swings across it on the way.

$$v_{t+1} = \beta v_t + \nabla L(\theta_t), \qquad \theta_{t+1} = \theta_t - \eta v_{t+1}$$

**Adam** also rescales each coordinate by the recent size of its gradient.

$$\theta_{t+1} = \theta_t - \eta \frac{\hat m_t}{\sqrt{\hat v_t} + \epsilon}$$

This is one toy surface with hand-picked step sizes. It illustrates behavior and does not rank the optimizers.

</details>

## Recognition

| Result | Event | Project |
|:--|:--|:--|
| **1st place** | Engineering Albania Student Hackathon, November 2026 | Graft |
| **1st place** | Innovation Bootcamp Albania, October 2026 | Kantora |
| **1st place** | Student StartUp Competition, April 2026 | AgroSmart |
| **2nd place** | CIT Tech Trek 2026 | KrestonFlow |
| **3rd place** | Startup City 8 | Kantora |
| **Highest Growth Potential** | Startup City 8 | AgroSmart |
| **Finalist** | JunctionX Tirana | EnergyShield AI |
| **Scholarship** | AADF National Scholarship | Holberton ML specialization |

## Toolbox

| Area | What I have used in projects |
|:--|:--|
| **Machine learning** | scikit-learn, PyTorch, feature engineering, classification, regression, clustering, anomaly detection |
| **Statistics** | hypothesis testing, bootstrap intervals, inverse-probability weighting, Monte Carlo, multiple-testing correction |
| **Data** | Python, pandas, NumPy, SciPy, SQL, PostgreSQL, Power BI, Jupyter |
| **Software** | TypeScript, JavaScript, React, Java, C, C++, Streamlit, Git, Linux, pytest |
| **Learning now** | deep learning, retrieval-augmented generation, LLM applications, agentic AI |

## More projects

<details>
<summary><b>Show nine more projects and coursework</b></summary>
<br>

| Project | What it is |
|:--|:--|
| [The Tipping Point](https://github.com/Mateos06/my-ml-project) | Team study of NYC taxi tips. I contributed the research paper, its figures and data checksums |
| [OncoLogic](https://github.com/Mateos06/OncoLogic) | Team course experiment: does a multivariate model beat a one-measurement rule? |
| [Kantora](https://github.com/Mateos06/kantora-next-demo) | Construction evidence review and client reporting demo. AI engineer on Team Vanguard |
| [Albania's Brain Drain](https://github.com/Mateos06/albania-brain-drain-analysis) | Independent analysis of migration, employment and demographic change |
| [Smart Ambulance Router](https://github.com/Mateos06/smart-ambulance-route-optimizer) | Java 3D dispatch simulator comparing Dijkstra and A* |
| [UniAssist](https://github.com/Mateos06/UniAssist-Intelligent-University-Information-Chatbot-and-Search-Engine) | Corpus and NLP experiments for a proposed university search service |
| [ParadigmCart](https://github.com/Mateos06/ParadigmCart) | One shopping-cart contract implemented in four programming paradigms |
| [Player Performance Dashboard](https://github.com/Mateos06/player-performance-dashboard) | Footballer analytics and clustering |
| [Holberton Machine Learning](https://github.com/Mateos06/holbertonschool-machine_learning) | Specialization coursework |

</details>

---

<p align="center">
  <b>Looking for someone who checks the baseline first?</b><br>
  <a href="https://www.linkedin.com/in/mateos-sharka-31143a336/">Message me on LinkedIn</a> or visit <a href="https://mateossharka.me">mateossharka.me</a>.
</p>

<p align="center"><sub>Every image on this page is generated by <a href="assets/src/build_assets.py">one Python script</a>. No trackers, no third-party widgets.</sub></p>
