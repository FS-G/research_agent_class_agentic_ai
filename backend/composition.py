from agents.analyst import AnalystAgent
from agents.critic import CriticAgent
from agents.reporter import ReporterAgent
from agents.research import ResearchAgent
from embeddings.embedder import Embedder
from graph.builder import GraphBuilder
from graph.router import Router
from llm.gemini import Gemini
from persistence.store import ReportStore
from qdrant.client_factory import ClientFactory
from retrieval.retriever import Retriever
from websearch.searcher import WebSearcher


class Container:
    """Composition root: wires every dependency into the compiled graph."""

    def __init__(self, settings):
        self.__settings = settings

    def graph(self):
        llm = self.__llm()
        research = ResearchAgent(
            self.__retriever(),
            self.__searcher(),
            llm,
            self.__settings.max_gap_searches,
        )
        analyst = AnalystAgent(llm)
        critic = CriticAgent(llm, max_loop_depth=self.__settings.max_loop_depth)
        reporter = ReporterAgent(llm, self.__store())
        builder = GraphBuilder(research, analyst, critic, reporter, Router())
        return builder.build()

    def __llm(self):
        return Gemini(self.__settings.gemini_api_key, self.__settings.llm_model)

    def __embedder(self):
        return Embedder(
            self.__settings.gemini_api_key,
            self.__settings.embedding_model,
            self.__settings.vector_size,
        )

    def __qdrant(self):
        return ClientFactory(
            self.__settings.qdrant_url,
            self.__settings.qdrant_api_key,
            self.__settings.qdrant_verify_ssl,
        ).create()

    def __retriever(self):
        return Retriever(
            self.__qdrant(),
            self.__embedder(),
            self.__settings.qdrant_collection,
            self.__settings.top_k,
        )

    def __searcher(self):
        return WebSearcher(
            self.__settings.tavily_api_key,
            self.__settings.max_web_results,
            self.__settings.tavily_max_query_chars,
        )

    def __store(self):
        return ReportStore(self.__settings.database_url)
