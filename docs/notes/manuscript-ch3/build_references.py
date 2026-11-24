"""Build the Chapter 1-3 reference list in the department's format as a .docx.

Format (from the manuscript): Courier New 12 pt, double-spaced, 0.5-inch
hanging indent; authors as "Surname, Given" joined by commas with ", and"
before the last; "Surname, Given, et al." for more than four authors; the
year in parentheses; the title of the work underlined; nothing italic.

Run: python build_references.py  ->  references_ch1-3.docx
"""

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.shared import Inches, Pt

# (authors, year, title, rest). `authors` is a list of "Surname, Given";
# more than four authors are written as the first author plus "et al.".
# A list with "ET AL" as its last item is already shortened.
R = [
    (["Absalamova, Diyora", "Muminov, Bahodir", "Absalamova, Gozal"], "2026",
     "O-RAG ontology-enhanced retrieval-augmented generation for the Uzbek legal domain",
     "In Proceedings of the 9th International Conference on Future Networks and Distributed Systems (ICFNDS ’25) (pp. 680–687). Association for Computing Machinery. https://doi.org/10.1145/3789692.3789782"),
    (["Anderson, David J."], "2010",
     "Kanban: Successful evolutionary change for your technology business",
     "Blue Hole Press."),
    (["Asai, Akari", "ET AL"], "2024",
     "Self-RAG: Learning to retrieve, generate, and critique through self-reflection",
     "In The Twelfth International Conference on Learning Representations (ICLR 2024) (pp. 9112–9141). https://proceedings.iclr.cc/paper_files/paper/2024/hash/25f7be9694d7b32d5cc670927b8091e1-Abstract-Conference.html"),
    (["Bandarkar, Lucas", "ET AL"], "2024",
     "The Belebele benchmark: A parallel reading comprehension dataset in 122 language variants",
     "In Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 749–775). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-long.44"),
    (["Barnett, Scott", "ET AL"], "2024",
     "Seven failure points when engineering a retrieval augmented generation system",
     "In Proceedings of the IEEE/ACM 3rd International Conference on AI Engineering – Software Engineering for AI (pp. 194–199). Association for Computing Machinery. https://doi.org/10.1145/3644815.3644945"),
    (["Barron, Ryan Calvin", "ET AL"], "2026",
     "Bridging legal knowledge and AI: Retrieval-augmented generation with vector stores, knowledge graphs, and hierarchical non-negative matrix factorization",
     "In Proceedings of the Twentieth International Conference on Artificial Intelligence and Law (ICAIL ’25) (pp. 51–60). Association for Computing Machinery. https://doi.org/10.1145/3769126.3769215"),
    (["Bautista, Cedric Isaiah D.", "Domingo, Alisandro N.", "Monteon, John Paul Benedict R.", "Comia, Lysa V."], "2026",
     "An empirical evaluation of open-source LLMs for Philippine labor law question answering using retrieval-augmented generation",
     "In 2026 22nd IEEE International Colloquium on Signal Processing & Its Applications (CSPA) (pp. 478–483). IEEE. https://doi.org/10.1109/CSPA68262.2026.11517829"),
    (["Beck, Kent", "ET AL"], "2001",
     "Manifesto for agile software development",
     "https://agilemanifesto.org/"),
    (["Castro, Sophia Erin Nicole D.", "Dellomas, Juan Paolo Angelo T.", "Pasia, Rani Noereene T.", "Comia, Lysa V."], "2026",
     "Legal knowledge grounding with retrieval-augmented generation: Evaluating LLMs on the Philippine Intellectual Property Code",
     "In 2026 International Conference on Integrated Intelligence and Cognitive Engineering (ICIICE) (pp. 1–6). IEEE. https://doi.org/10.1109/ICIICE69672.2026.11565418"),
    (["Chalkidis, Ilias", "ET AL"], "2022",
     "LexGLUE: A benchmark dataset for legal language understanding in English",
     "In Proceedings of the 60th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 4310–4330). Association for Computational Linguistics. https://doi.org/10.18653/v1/2022.acl-long.297"),
    (["Chen, Jiawei", "Lin, Hongyu", "Han, Xianpei", "Sun, Le"], "2024",
     "Benchmarking large language models in retrieval-augmented generation",
     "Proceedings of the AAAI Conference on Artificial Intelligence, 38(16), 17754–17762. https://doi.org/10.1609/aaai.v38i16.29728"),
    (["Chen, Jianlyu", "ET AL"], "2024",
     "M3-Embedding: Multi-linguality, multi-functionality, multi-granularity text embeddings through self-knowledge distillation",
     "In Findings of the Association for Computational Linguistics: ACL 2024. Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.findings-acl.137"),
    (["Chirkova, Nadezhda", "ET AL"], "2024",
     "Retrieval-augmented generation in multilingual settings",
     "In Proceedings of the 1st Workshop on Towards Knowledgeable Language Models (KnowLLM 2024) (pp. 177–188). Association for Computational Linguistics. https://aclanthology.org/2024.knowllm-1.15"),
    (["Cho, Minhan", "ET AL"], "2026",
     "KCC: Korean civil case dataset for legal information retrieval",
     "In Proceedings of the 49th International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR ’26) (pp. 3117–3123). Association for Computing Machinery. https://doi.org/10.1145/3805712.3808594"),
    (["Cohen, Jacob"], "1960",
     "A coefficient of agreement for nominal scales",
     "Educational and Psychological Measurement, 20(1), 37–46. https://doi.org/10.1177/001316446002000104"),
    (["Efron, Bradley", "Tibshirani, Robert J."], "1993",
     "An introduction to the bootstrap",
     "Chapman & Hall."),
    (["Es, Shahul", "James, Jithin", "Espinosa Anke, Luis", "Schockaert, Steven"], "2024",
     "RAGAs: Automated evaluation of retrieval augmented generation",
     "In N. Aletras & O. De Clercq (Eds.), Proceedings of the 18th Conference of the European Chapter of the Association for Computational Linguistics: System Demonstrations (pp. 150–158). Association for Computational Linguistics. https://aclanthology.org/2024.eacl-demo.16"),
    (["Fei, Zhiwei", "ET AL"], "2024",
     "LawBench: Benchmarking legal knowledge of large language models",
     "In Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (pp. 7933–7962). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.emnlp-main.452"),
    (["Gao, Luyu", "Ma, Xueguang", "Lin, Jimmy", "Callan, Jamie"], "2023",
     "Precise zero-shot dense retrieval without relevance labels",
     "In Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 1762–1777). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.acl-long.99"),
    (["Guha, Neel", "ET AL"], "2023",
     "LegalBench: A collaboratively built benchmark for measuring legal reasoning in large language models",
     "In Advances in Neural Information Processing Systems (Vol. 36, pp. 44123–44279) (Datasets and Benchmarks Track). https://proceedings.neurips.cc/paper_files/paper/2023/hash/89e44582fd28ddfea1ea4dcb0ebbf4b0-Abstract.html"),
    (["Haakman, Mark", "Cruz, Luís", "Huijgens, Hennie", "van Deursen, Arie"], "2021",
     "AI lifecycle models need to be revised: An exploratory study in Fintech",
     "Empirical Software Engineering, 26(5), Article 95. https://doi.org/10.1007/s10664-021-09993-1"),
    (["Hada, Rishav", "ET AL"], "2024",
     "Are large language model-based evaluators the solution to scaling up multilingual evaluation?",
     "In Findings of the Association for Computational Linguistics: EACL 2024 (pp. 1051–1070). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.findings-eacl.71"),
    (["Hakim, Safayat Bin", "Adil, Muhammad", "Velasquez, Alvaro", "Song, Houbing Herbert"], "2025",
     "SymRAG: Efficient neuro-symbolic retrieval through adaptive query routing",
     "In Proceedings of the 19th International Conference on Neurosymbolic Learning and Reasoning (Proceedings of Machine Learning Research, Vol. 284, pp. 540–564). PMLR. https://proceedings.mlr.press/v284/hakim25a.html"),
    (["Holm, Sture"], "1979",
     "A simple sequentially rejective multiple test procedure",
     "Scandinavian Journal of Statistics, 6(2), 65–70."),
    (["Izacard, Gautier", "ET AL"], "2023",
     "Atlas: Few-shot learning with retrieval augmented language models",
     "Journal of Machine Learning Research, 24(251), 1–43. https://www.jmlr.org/papers/v24/23-0037.html"),
    (["Järvelin, Kalervo", "Kekäläinen, Jaana"], "2002",
     "Cumulated gain-based evaluation of IR techniques",
     "ACM Transactions on Information Systems, 20(4), 422–446. https://doi.org/10.1145/582415.582418"),
    (["Jeong, Soyeong", "ET AL"], "2024",
     "Adaptive-RAG: Learning to adapt retrieval-augmented large language models through question complexity",
     "In Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers) (pp. 7036–7050). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.naacl-long.389"),
    (["Jiang, Zhengbao", "ET AL"], "2023",
     "Active retrieval augmented generation",
     "In Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (pp. 7969–7992). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.emnlp-main.495"),
    (["Kanban University"], "n.d.",
     "The official guide to the Kanban method",
     "Retrieved November 24, 2026, from https://kanban.university/kanban-guide/"),
    (["Kapoor, Sayash", "Narayanan, Arvind"], "2023",
     "Leakage and the reproducibility crisis in machine-learning-based science",
     "Patterns, 4(9), Article 100804. https://doi.org/10.1016/j.patter.2023.100804"),
    (["Kim, Junghwan", "ET AL"], "2025",
     "LegisFlow: Enhancing Korean legal research with temporal-aware LLM interfaces",
     "In Proceedings of the 38th Annual ACM Symposium on User Interface Software and Technology (UIST ’25) (Article 142). Association for Computing Machinery. https://doi.org/10.1145/3746059.3747752"),
    (["Kondo, Ryoma", "ET AL"], "2025",
     "Capturing legal reasoning paths from facts to law in court judgments using knowledge graphs",
     "In Proceedings of the 13th Knowledge Capture Conference 2025 (K-CAP ’25) (pp. 103–110). Association for Computing Machinery. https://doi.org/10.1145/3731443.3771354"),
    (["Lai, Jinqi", "ET AL"], "2024",
     "Large language models in law: A survey",
     "AI Open, 5, 181–196. https://doi.org/10.1016/j.aiopen.2024.09.002"),
    (["Landis, J. Richard", "Koch, Gary G."], "1977",
     "The measurement of observer agreement for categorical data",
     "Biometrics, 33(1), 159–174. https://doi.org/10.2307/2529310"),
    (["Li, Bryan", "ET AL"], "2025",
     "Multilingual retrieval augmented generation for culturally-sensitive tasks: A benchmark for cross-lingual robustness",
     "In Findings of the Association for Computational Linguistics: ACL 2025 (pp. 4215–4241). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.findings-acl.219"),
    (["Li, Haitao", "ET AL"], "2025",
     "LexRAG: Benchmarking retrieval-augmented generation in multi-turn legal consultation conversation",
     "In Proceedings of the 48th International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR ’25) (pp. 3606–3615). Association for Computing Machinery. https://doi.org/10.1145/3726302.3730340"),
    (["Limkonchotiwat, Peerat", "ET AL"], "2022",
     "CL-ReLKT: Cross-lingual language knowledge transfer for multilingual retrieval question answering",
     "In Findings of the Association for Computational Linguistics: NAACL 2022 (pp. 2141–2155). Association for Computational Linguistics. https://doi.org/10.18653/v1/2022.findings-naacl.165"),
    (["Liu, Nelson F.", "ET AL"], "2024",
     "Lost in the middle: How language models use long contexts",
     "Transactions of the Association for Computational Linguistics, 12, 157–173. https://doi.org/10.1162/tacl_a_00638"),
    (["Liu, Wei", "ET AL"], "2025",
     "XRAG: Cross-lingual retrieval-augmented generation",
     "In Findings of the Association for Computational Linguistics: EMNLP 2025 (pp. 15669–15690). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.findings-emnlp.849"),
    (["Longpre, Shayne", "Lu, Yi", "Daiber, Joachim"], "2021",
     "MKQA: A linguistically diverse benchmark for multilingual open domain question answering",
     "Transactions of the Association for Computational Linguistics, 9, 1389–1406. https://doi.org/10.1162/tacl_a_00433"),
    (["Lovenia, Holy", "ET AL"], "2024",
     "SEACrowd: A multilingual multimodal data hub and benchmark suite for Southeast Asian languages",
     "In Y. Al-Onaizan, M. Bansal, & Y.-N. Chen (Eds.), Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (pp. 5155–5203). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.emnlp-main.296"),
    (["Ma, Xinbei", "ET AL"], "2023",
     "Query rewriting in retrieval-augmented large language models",
     "In Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (pp. 5303–5315). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.emnlp-main.322"),
    (["Ma, Yixiao", "ET AL"], "2023",
     "Incorporating structural information into legal case retrieval",
     "ACM Transactions on Information Systems, 42(2), Article 40. https://doi.org/10.1145/3609796"),
    (["Magesh, Varun", "ET AL"], "2025",
     "Hallucination-free? Assessing the reliability of leading AI legal research tools",
     "Journal of Empirical Legal Studies, 22(2), 216–242. https://doi.org/10.1111/jels.12413"),
    (["Mallen, Alex", "ET AL"], "2023",
     "When not to trust language models: Investigating effectiveness of parametric and non-parametric memories",
     "In Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 9802–9822). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.acl-long.546"),
    (["Marina, Maria", "ET AL"], "2025",
     "LLM-independent adaptive RAG: Let the question speak for itself",
     "In Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing (pp. 8708–8720). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.emnlp-main.439"),
    (["McNemar, Quinn"], "1947",
     "Note on the sampling error of the difference between correlated proportions or percentages",
     "Psychometrika, 12(2), 153–157. https://doi.org/10.1007/BF02295996"),
    (["Miranda, Lester James V."], "2023",
     "Developing a named entity recognition dataset for Tagalog",
     "In D. Wijaya, A. F. Aji, C. Vania, G. I. Winata, & A. Purwarianti (Eds.), Proceedings of the First Workshop in South East Asian Language Processing (pp. 13–20). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.sealp-1.2"),
    (["Miranda, Lester James V.", "ET AL"], "2025",
     "FilBench: Can LLMs understand and generate Filipino?",
     "In C. Christodoulopoulos, T. Chakraborty, C. Rose, & V. Peng (Eds.), Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing (pp. 2496–2529). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.emnlp-main.127"),
    (["Montalan, Jann Railey", "ET AL"], "2025",
     "Batayan: A Filipino NLP benchmark for evaluating large language models",
     "In W. Che, J. Nabende, E. Shutova, & M. T. Pilehvar (Eds.), Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 31239–31273). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.acl-long.1509"),
    (["Muennighoff, Niklas", "Tazi, Nouamane", "Magne, Loïc", "Reimers, Nils"], "2023",
     "MTEB: Massive text embedding benchmark",
     "In Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics (pp. 2014–2037). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.eacl-main.148"),
    (["Nahar, Nadia", "Zhou, Shurui", "Lewis, Grace", "Kästner, Christian"], "2022",
     "Collaboration challenges in building ML-enabled systems: Communication, documentation, engineering, and process",
     "In Proceedings of the 44th International Conference on Software Engineering (pp. 413–425). Association for Computing Machinery. https://doi.org/10.1145/3510003.3510209"),
    (["Nghiem, Le Hieu", "Huy, Tran Ngoc", "ThanhThuong, Huynh Thi", "Thanh, Mai Trung"], "2026",
     "Vietnamese traffic law documents query application based on large language models and retrieval-augmented generation",
     "In Proceedings of the 2026 11th International Conference on Intelligent Information Technology (ICIIT ’26) (pp. 179–186). Association for Computing Machinery. https://doi.org/10.1145/3805862.3805889"),
    (["Nguyen, Xuan-Phi", "ET AL"], "2024",
     "SeaLLMs: Large language models for Southeast Asia",
     "In Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 3: System Demonstrations) (pp. 294–304). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-demos.28"),
    (["Nigatu, Hellina Hailu", "ET AL"], "2024",
     "The Zeno’s paradox of “low-resource” languages",
     "In Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (pp. 17753–17774). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.emnlp-main.983"),
    (["Niu, Cheng", "ET AL"], "2024",
     "RAGTruth: A hallucination corpus for developing trustworthy retrieval-augmented language models",
     "In Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 10862–10878). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-long.585"),
    (["Nosek, Brian A.", "Ebersole, Charles R.", "DeHaven, Alexander C.", "Mellor, David T."], "2018",
     "The preregistration revolution",
     "Proceedings of the National Academy of Sciences, 115(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114"),
    (["Özkan, Necmettin", "Bal, Şevval", "Gürgen Erdoğan, Tuğba", "Gök, Mehmet Şahin"], "2022",
     "Scrum, Kanban or a mix of both? A systematic literature review",
     "Annals of Computer Science and Information Systems, 30, 883–893. https://doi.org/10.15439/2022F143"),
    (["Pagdanganan, John Matthew T.", "Gayagoy, Ricardo T.", "Del Rosario, Jamie", "Comia, Lysa V."], "2026",
     "A closed-corpus hybrid retrieval-augmented legal assistant and large language models for Lex9165 system",
     "In 2026 22nd IEEE International Colloquium on Signal Processing & Its Applications (CSPA) (pp. 466–471). IEEE. https://doi.org/10.1109/CSPA68262.2026.11517732"),
    (["Panickssery, Arjun", "Bowman, Samuel R.", "Feng, Shi"], "2024",
     "LLM evaluators recognize and favor their own generations",
     "In Advances in Neural Information Processing Systems (Vol. 37, pp. 68772–68802). https://proceedings.neurips.cc/paper_files/paper/2024/hash/7f1f0218e45f5414c79c0679633e47bc-Abstract-Conference.html"),
    (["Parnin, Chris", "ET AL"], "2025",
     "Building your own product copilot: Challenges, opportunities, and needs",
     "In 2025 IEEE International Conference on Software Analysis, Evolution and Reengineering (pp. 338–348). IEEE. https://doi.org/10.1109/SANER64311.2025.00039"),
    (["Qin, Weicong", "ET AL"], "2024",
     "Explicitly integrating judgment prediction with legal document retrieval: A law-guided generative approach",
     "In Proceedings of the 47th International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR ’24) (pp. 2210–2220). Association for Computing Machinery. https://doi.org/10.1145/3626772.3657717"),
    (["Rahmani, Hossein A.", "ET AL"], "2024",
     "Synthetic test collections for retrieval evaluation",
     "In Proceedings of the 47th International ACM SIGIR Conference on Research and Development in Information Retrieval. https://doi.org/10.1145/3626772.3657942"),
    (["Ram, Ori", "ET AL"], "2023",
     "In-context retrieval-augmented language models",
     "Transactions of the Association for Computational Linguistics, 11, 1316–1331. https://doi.org/10.1162/tacl_a_00605"),
    (["Ru, Dongyu", "ET AL"], "2024",
     "RAGChecker: A fine-grained framework for diagnosing retrieval-augmented generation",
     "In Advances in Neural Information Processing Systems (Vol. 37, pp. 21999–22027). https://proceedings.neurips.cc/paper_files/paper/2024/hash/27245589131d17368cccdfa990cbf16e-Abstract.html"),
    (["Saad-Falcon, Jon", "Khattab, Omar", "Potts, Christopher", "Zaharia, Matei"], "2024",
     "ARES: An automated evaluation framework for retrieval-augmented generation systems",
     "In Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers) (pp. 338–354). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.naacl-long.20"),
    (["Saltz, Jeffrey S.", "Heckman, Robert R."], "2018",
     "A scalable methodology to guide student teams executing computing projects",
     "ACM Transactions on Computing Education, 18(2), 1–19. https://doi.org/10.1145/3145477"),
    (["Saltz, Jeffrey", "Shamshurin, Ivan", "Crowston, Kevin"], "2017",
     "Comparing data science project management methodologies via a controlled experiment",
     "In Proceedings of the 50th Hawaii International Conference on System Sciences (pp. 1013–1022). https://doi.org/10.24251/HICSS.2017.120"),
    (["Santhanam, Keshav", "ET AL"], "2022",
     "ColBERTv2: Effective and efficient retrieval via lightweight late interaction",
     "In Proceedings of the 2022 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (pp. 3715–3734). Association for Computational Linguistics. https://doi.org/10.18653/v1/2022.naacl-main.272"),
    (["Sarthi, Parth", "ET AL"], "2024",
     "RAPTOR: Recursive abstractive processing for tree-organized retrieval",
     "In The Twelfth International Conference on Learning Representations (ICLR 2024). https://proceedings.iclr.cc/paper_files/paper/2024/file/8a2acd174940dbca361a6398a4f9df91-Paper-Conference.pdf"),
    (["Senapathi, Mali", "Drury-Grogan, Meghann L."], "2021",
     "Systems thinking approach to implementing Kanban: A case study",
     "Journal of Software: Evolution and Process, 33(4), Article e2322. https://doi.org/10.1002/smr.2322"),
    (["Shaham, Uri", "ET AL"], "2024",
     "Multilingual instruction tuning with just a pinch of multilinguality",
     "In Findings of the Association for Computational Linguistics: ACL 2024 (pp. 2304–2317). Association for Computational Linguistics. https://aclanthology.org/2024.findings-acl.136/"),
    (["Shao, Yunqiu", "ET AL"], "2024",
     "An intent taxonomy of legal case retrieval",
     "ACM Transactions on Information Systems, 42(2), Article 62. https://doi.org/10.1145/3626093"),
    (["Shi, Weijia", "ET AL"], "2024",
     "REPLUG: Retrieval-augmented black-box language models",
     "In Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers) (pp. 8371–8384). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.naacl-long.463"),
    (["Singh, Shivalika", "ET AL"], "2024",
     "Aya dataset: An open-access collection for multilingual instruction tuning",
     "In Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 11521–11567). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-long.620"),
    (["Su, Weihang", "ET AL"], "2025",
     "JuDGE: Benchmarking judgment document generation for Chinese legal system",
     "In Proceedings of the 48th International ACM SIGIR Conference on Research and Development in Information Retrieval (SIGIR ’25) (pp. 3573–3583). Association for Computing Machinery. https://doi.org/10.1145/3726302.3730295"),
    (["Tiopes, John Syte L.", "Tiopes, John Best L.", "Orlanda, Wilmar S.", "Desoloc, Ronnel A."], "2026",
     "BALANGAY-RAG: Adaptive pre-generation retrieval and abstention for Filipino-English code-switched queries",
     "Journal of Interdisciplinary Perspectives, 4(10), 436–447. https://doi.org/10.69569/jip.2026.443x"),
    (["Tran, Thanh Cong", "Nguyen, Phuong Minh", "Nguyen, Minh Le"], "2026",
     "Legal case entailment via optimal transport–enhanced retrieval and large language model ranking",
     "ACM Transactions on Knowledge Discovery from Data, 20(3), Article 42. https://doi.org/10.1145/3789254"),
    (["Trivedi, Harsh", "Balasubramanian, Niranjan", "Khot, Tushar", "Sabharwal, Ashish"], "2023",
     "Interleaving retrieval with chain-of-thought reasoning for knowledge-intensive multi-step questions",
     "In Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 10014–10037). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.acl-long.557"),
    (["United Nations"], "2025",
     "The Sustainable Development Goals report 2025",
     "United Nations. https://unstats.un.org/sdgs/report/2025/The-Sustainable-Development-Goals-Report-2025.pdf"),
    (["Üstün, Ahmet", "ET AL"], "2024",
     "Aya model: An instruction finetuned open-access multilingual language model",
     "In Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (pp. 15894–15939). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-long.845"),
    (["Voorhees, Ellen M.", "Harman, Donna K."], "2005", None, None),  # edited book, special-cased below
    (["Wang, Liang", "Yang, Nan", "Wei, Furu"], "2023",
     "Query2doc: Query expansion with large language models",
     "In Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (pp. 9414–9423). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.emnlp-main.585"),
    (["Weber, Alexander Arno", "ET AL"], "2024",
     "Investigating multilingual instruction-tuning: Do polyglot models demand for multilingual instructions?",
     "In Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (pp. 20829–20855). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.emnlp-main.1159"),
    (["Xiang, Ziyu", "Luo, Yinhui", "Fu, Qiang", "Xu, Wenhao"], "2025",
     "Civil aviation legal retrieval and analysis based on RAG",
     "In Proceedings of the 5th International Conference on Artificial Intelligence and Computer Engineering (ICAICE ’24) (pp. 351–357). Association for Computing Machinery. https://doi.org/10.1145/3716895.3716958"),
    (["Xu, Nuo", "ET AL"], "2025",
     "How vital is the jurisprudential relevance: Law article-intervened legal case retrieval and matching",
     "ACM Transactions on Information Systems, 43(4), Article 85. https://doi.org/10.1145/3725729"),
    (["Zhang, Xinyu", "Ma, Xueguang", "Shi, Peng", "Lin, Jimmy"], "2021",
     "Mr. TyDi: A multi-lingual benchmark for dense retrieval",
     "In Proceedings of the 1st Workshop on Multilingual Representation Learning (pp. 127–137). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.mrl-1.12"),
    (["Zhang, Xinyu", "ET AL"], "2023",
     "MIRACL: A multilingual retrieval dataset covering 18 diverse languages",
     "Transactions of the Association for Computational Linguistics, 11, 1114–1131. https://doi.org/10.1162/tacl_a_00595"),
    (["Zhao, Qingfei", "ET AL"], "2024",
     "LongRAG: A dual-perspective retrieval-augmented generation paradigm for long-context question answering",
     "In Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (pp. 22600–22632). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.emnlp-main.1259"),
    (["Zheng, Lucia", "ET AL"], "2025",
     "A reasoning-focused legal retrieval benchmark",
     "In Proceedings of the 2025 Symposium on Computer Science and Law (CSLAW ’25) (pp. 169–193). Association for Computing Machinery. https://doi.org/10.1145/3709025.3712219"),
    (["Zhou, Youchao", "Huang, Heyan", "Wu, Zhijing"], "2023",
     "Boosting legal case retrieval by query content selection with large language models",
     "In Proceedings of the Annual International ACM SIGIR Conference on Research and Development in Information Retrieval in the Asia Pacific Region (SIGIR-AP ’23) (pp. 176–184). Association for Computing Machinery. https://doi.org/10.1145/3624918.3625328"),
]


def authors_text(names):
    if names[-1] == "ET AL":
        return f"{names[0]}, et al."
    if len(names) > 4:
        return f"{names[0]}, et al."
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + ", and " + names[-1]


def add_entry(doc, parts):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Inches(0.5)
    pf.first_line_indent = Inches(-0.5)
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    pf.space_after = Pt(0)
    for text, underline in parts:
        run = p.add_run(text)
        run.font.name = "Courier New"
        run.font.size = Pt(12)
        run.underline = underline


def main():
    doc = Document()
    head = doc.add_paragraph()
    head.alignment = 1
    head.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    r = head.add_run("REFERENCES")
    r.font.name = "Courier New"
    r.font.size = Pt(12)
    for names, year, title, rest in R:
        if title is None:  # Voorhees & Harman, edited book
            add_entry(doc, [
                (authors_text(names) + " (Eds.) (2005). ", False),
                ("TREC: Experiment and evaluation in information retrieval", True),
                (". MIT Press.", False),
            ])
            continue
        end = "" if title.endswith(("?", "!")) else "."
        add_entry(doc, [
            (f"{authors_text(names)} ({year}). ", False),
            (title, True),
            (f"{end} {rest}", False),
        ])
    doc.save("references_ch1-3.docx")
    missing = [n for n, *_ in R if any("??" in x for x in n)]
    print(f"{len(R)} entries; {len(missing)} with names still to fill")


if __name__ == "__main__":
    main()
