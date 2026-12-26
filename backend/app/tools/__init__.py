"""Every tool, in the order the palette shows them. A tool's id comes from its MANIFEST."""
from app.tools.append_fields import AppendFieldsNode
from app.tools.auto_field import AutoFieldNode
from app.tools.azure_blob import AzureBlobInputNode, AzureBlobOutputNode
from app.tools.binning import BinningNode
from app.tools.browse import BrowseNode
from app.tools.clustering import ClusteringNode
from app.tools.correlation import CorrelationNode
from app.tools.count_records import CountRecordsNode
from app.tools.create_samples import CreateSamplesNode
from app.tools.data_cleansing import CleansingNode
from app.tools.data_profiler import DataProfilerNode
from app.tools.database_input import DatabaseInputExecutor
from app.tools.database_output import DatabaseOutputExecutor
from app.tools.datetime_parser import DateTimeNode
from app.tools.download import DownloadNode
from app.tools.dynamic_input import DynamicInputNode
from app.tools.dynamic_rename import DynamicRenameNode
from app.tools.evaluate import EvaluateNode
from app.tools.field_info import FieldInfoNode
from app.tools.file_input import FileInputNode
from app.tools.file_output import FileOutputNode
from app.tools.filter import FilterNode
from app.tools.find_replace import FindReplaceNode
from app.tools.folder_input import FolderInputNode
from app.tools.forecast import ForecastNode
from app.tools.formula import FormulaNode
from app.tools.frequency_table import FrequencyTableNode
from app.tools.fuzzy_match import FuzzyMatchNode
from app.tools.gcs_input import GCSInputNode
from app.tools.gcs_output import GCSOutputNode
from app.tools.gemini_ai import GeminiAINode
from app.tools.generate_rows import GenerateRowsNode
from app.tools.google_sheets_input import GoogleSheetsInputNode
from app.tools.google_sheets_output import GoogleSheetsOutputNode
from app.tools.hypothesis_test import HypothesisTestNode
from app.tools.image_caption import ImageCaptionNode
from app.tools.imputation import ImputationNode
from app.tools.join import JoinNode
from app.tools.json_parse import JSONParseNode
from app.tools.llm_chunker import LLMChunkerNode
from app.tools.mask_data import MaskDataNode
from app.tools.multi_field_formula import MultiFieldFormulaNode
from app.tools.multi_row_formula import MultiRowFormulaNode
from app.tools.outliers import OutliersNode
from app.tools.pivot import PivotNode
from app.tools.predict import PredictNode
from app.tools.python_code import PythonCodeNode
from app.tools.rank import RankNode
from app.tools.record_id import RecordIDNode
from app.tools.regex import RegexNode
from app.tools.report_builder import ReportBuilderNode
from app.tools.running_total import RunningTotalNode
from app.tools.s3 import S3InputNode, S3OutputNode
from app.tools.sampling import SamplingNode
from app.tools.select import SelectNode
from app.tools.select_records import SelectRecordsNode
from app.tools.sort import SortNode
from app.tools.summarize import SummarizeNode
from app.tools.text_input import TextInputNode
from app.tools.text_to_columns import TextToColumnsNode
from app.tools.transpose import TransposeNode
from app.tools.union import UnionNode
from app.tools.unique import UniqueNode
from app.tools.unpivot import UnpivotNode
from app.tools.validate_data import ValidateDataNode
from app.tools.visualization import VisualizationNode
from app.tools.weighted_average import WeightedAverageNode

_TOOLS = [
    FileInputNode,
    TextInputNode,
    DatabaseInputExecutor,
    FolderInputNode,
    DynamicInputNode,
    BrowseNode,
    FileOutputNode,
    DatabaseOutputExecutor,
    FilterNode,
    SelectNode,
    FormulaNode,
    SortNode,
    UniqueNode,
    CleansingNode,
    ImputationNode,
    RecordIDNode,
    SamplingNode,
    SelectRecordsNode,
    RankNode,
    BinningNode,
    AutoFieldNode,
    MultiFieldFormulaNode,
    MultiRowFormulaNode,
    GenerateRowsNode,
    JoinNode,
    UnionNode,
    AppendFieldsNode,
    FindReplaceNode,
    TextToColumnsNode,
    RegexNode,
    DateTimeNode,
    JSONParseNode,
    SummarizeNode,
    PivotNode,
    UnpivotNode,
    TransposeNode,
    RunningTotalNode,
    CountRecordsNode,
    WeightedAverageNode,
    ValidateDataNode,
    OutliersNode,
    FuzzyMatchNode,
    MaskDataNode,
    FieldInfoNode,
    DataProfilerNode,
    FrequencyTableNode,
    CorrelationNode,
    HypothesisTestNode,
    CreateSamplesNode,
    PredictNode,
    EvaluateNode,
    ClusteringNode,
    ForecastNode,
    VisualizationNode,
    ReportBuilderNode,
    S3InputNode,
    S3OutputNode,
    AzureBlobInputNode,
    AzureBlobOutputNode,
    GCSInputNode,
    GCSOutputNode,
    GoogleSheetsInputNode,
    GoogleSheetsOutputNode,
    GeminiAINode,
    ImageCaptionNode,
    LLMChunkerNode,
    DownloadNode,
    PythonCodeNode,
    DynamicRenameNode,
]

NODE_CLASSES = {tool.MANIFEST["id"]: tool for tool in _TOOLS}
