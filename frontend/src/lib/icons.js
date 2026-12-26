// Only the icons in use are bundled. A tool that asks for another one gets a plain square.
import {
  Activity, AlignJustify, Blocks, LayoutGrid, ListChecks, ListPlus, PanelRightClose, Tally5, Wand, ArrowDownUp, ArrowLeftRight, ArrowUpDown, BarChart3, Binary, Bot, Braces, Brackets, BrainCircuit, Calculator, CalendarClock, CalendarPlus, ChartBar, ChartColumn, ChartColumnStacked,
  ChartLine, ChartPie, Cloud, CloudDownload, CloudUpload, Code, Columns, Columns3, Combine, Database, DatabaseZap, Dices, EyeOff, FileJson, FilePlus, FileSpreadsheet, FileStack, FileText, Filter, Fingerprint,
  FlaskConical, FolderOpen, GitMerge, Globe, Grid3x3, Group, Hash, Image, Info, Layers, ListFilter, ListOrdered, Medal, MessageSquare, PaintBucket, PencilLine, Replace, Rows3, Save, Scale, ScanSearch, Scissors, Search,
  Settings, ShieldCheck, Sigma, SplitSquareHorizontal, Split, Sparkles, Square, Table, TableProperties, Target, TestTubes, TrendingUp, Type, Wand2, Waypoints,
} from 'lucide-react'

const ICONS = {
  Activity, AlignJustify, Blocks, LayoutGrid, ListChecks, ListPlus, PanelRightClose, Tally5, Wand, ArrowDownUp, ArrowLeftRight, ArrowUpDown, BarChart3, Binary, Bot, Braces, Brackets, BrainCircuit, Calculator, CalendarClock, CalendarPlus, ChartBar, ChartColumn, ChartColumnStacked,
  ChartLine, ChartPie, Cloud, CloudDownload, CloudUpload, Code, Columns, Columns3, Combine, Database, DatabaseZap, Dices, EyeOff, FileJson, FilePlus, FileSpreadsheet, FileStack, FileText, Filter, Fingerprint,
  FlaskConical, FolderOpen, GitMerge, Globe, Grid3x3, Group, Hash, Image, Info, Layers, ListFilter, ListOrdered, Medal, MessageSquare, PaintBucket, PencilLine, Replace, Rows3, Save, Scale, ScanSearch, Scissors, Search,
  Settings, ShieldCheck, Sigma, SplitSquareHorizontal, Split, Sparkles, Square, Table, TableProperties, Target, TestTubes, TrendingUp, Type, Wand2, Waypoints,
}
export const iconFor = (tool) => ICONS[tool?.icon] ?? Square
export const hasIcon = (name) => name in ICONS

export const CATEGORIES = [
  ['favorites', 'Favorites'], ['inout', 'In / Out'], ['prep', 'Preparation'], ['join', 'Join'], ['parse', 'Parse'], ['transform', 'Transform'], ['quality', 'Data Quality'],
  ['investigation', 'Statistics'], ['datascience', 'Data Science'], ['reporting', 'Reporting'], ['cloud', 'Cloud'], ['ai', 'AI'], ['developer', 'Developer'], ['Development', 'Sandbox'],
]

export const BOX_COLORS = ['#2563eb', '#0f9d76', '#e07b16', '#9b4dca', '#d6336c', '#64748b']
export const NOTE_COLORS = ['#fde68a', '#bfdbfe', '#bbf7d0', '#fbcfe8', '#ddd6fe', '#e2e8f0']
