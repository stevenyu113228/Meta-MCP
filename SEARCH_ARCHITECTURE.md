# Meta-MCP Search Architecture

## 🎯 Two-Stage LLM Search Process

Meta-MCP now implements a sophisticated two-stage search architecture that uses LLM twice for optimal tool discovery:

```
┌─────────────────────────────────────────────────────────────────┐
│                         User / AI Agent                          │
│  Query: "I need to scan a network to find open ports"           │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Meta-MCP Server                             │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ STAGE 1: Query Optimization (Internal LLM)              │   │
│  │                                                           │   │
│  │ Input: "I need to scan a network to find open ports"    │   │
│  │ LLM Model: gpt-5 (temperature: 0.3)                    │   │
│  │ Action: Extract concise keywords                         │   │
│  │ Output: ["nmap", "port scan", "network"]                │   │
│  └─────────────────────────────────────────────────────────┘   │
│                             │                                     │
│                             ▼                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ STAGE 2: Semantic Search (Embeddings)                   │   │
│  │                                                           │   │
│  │ For each optimized keyword:                              │   │
│  │   - "nmap" → Embedding → Chroma Vector Search           │   │
│  │   - "port scan" → Embedding → Chroma Vector Search      │   │
│  │   - "network" → Embedding → Chroma Vector Search        │   │
│  │                                                           │   │
│  │ Action: Merge and deduplicate results                    │   │
│  │ Output: [ad011f54_nmap_scan, ad011f54_masscan, ...]     │   │
│  └─────────────────────────────────────────────────────────┘   │
│                             │                                     │
│                             ▼                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ STAGE 3: Result Aggregation                              │   │
│  │                                                           │   │
│  │ Returns:                                                  │   │
│  │ {                                                         │   │
│  │   "original_query": "I need to scan...",                 │   │
│  │   "optimized_keywords": ["nmap", "port scan"],           │   │
│  │   "search_type": "llm-optimized + semantic",             │   │
│  │   "count": 5,                                             │   │
│  │   "tools": [...]                                          │   │
│  │ }                                                         │   │
│  └─────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

## 🔄 Search Flow Details

### Stage 1: Query Optimization

**Purpose**: Convert verbose user queries into concise, effective search keywords

**Input**: Raw user query (can be verbose, natural language)
```
"I need to scan a network to find open ports and vulnerabilities"
```

**Process**:
1. Send query to LLM (gpt-5)
2. System prompt instructs LLM to extract 1-3 keywords
3. LLM removes filler words, explanations, context
4. LLM focuses on tool names, actions, technologies

**Output**: List of optimized keywords
```
["nmap", "port scan", "vulnerability"]
```

**Key Features**:
- Uses gpt-5 for advanced query understanding
- Low temperature (0.3) for consistent results
- Falls back to original query if LLM fails

### Stage 2: Semantic Search

**Purpose**: Find relevant tools using embeddings

**Input**: Optimized keywords from Stage 1

**Process**:
1. For each keyword, perform embedding search
2. Chroma vector store finds semantically similar tools
3. Merge results from all keywords
4. Remove duplicates

**Output**: List of tool IDs with relevance scores

**Key Features**:
- Multiple keywords increase recall
- Semantic matching finds related tools
- Deduplication prevents duplicate results

### Stage 3: Result Aggregation

**Purpose**: Return comprehensive search results with metadata

**Output**:
```json
{
  "original_query": "I need to scan a network...",
  "optimized_keywords": ["nmap", "port scan", "vulnerability"],
  "search_type": "llm-optimized + semantic",
  "count": 5,
  "tools": [
    {
      "id": "ad011f54_nmap_scan",
      "name": "nmap_scan",
      "description": "Network scanning with Nmap",
      "category": "network",
      "usage_count": 42
    }
  ]
}
```

## 🚀 Search Type Hierarchy

The system uses different search strategies with automatic fallback:

1. **`llm-optimized + semantic`** (Best)
   - Query optimized by LLM
   - Semantic search using embeddings
   - Highest accuracy

2. **`llm-optimized + keyword`** (Good)
   - Query optimized by LLM
   - Keyword-based SQL search
   - Used when embeddings unavailable

3. **`semantic`** (Fallback)
   - Original query used directly
   - Semantic search using embeddings
   - Used when LLM optimizer fails

4. **`keyword`** (Last Resort)
   - Original query used directly
   - Keyword-based SQL search
   - Used when both LLM and embeddings fail

## 💡 Benefits

### 1. Better Search Accuracy
- LLM extracts intent from verbose queries
- Multiple keywords increase coverage
- Semantic search finds related tools

### 2. User-Friendly
- Users can use natural language
- No need to memorize tool names
- System handles query refinement

### 3. Transparent
- Returns optimized keywords
- Shows search type used
- Users understand how results were found

### 4. Robust Fallback
- Multiple fallback strategies
- Always returns results
- Graceful degradation

## 📊 Example Transformations

### Example 1: Verbose Query
```
Input:  "I need a tool to scan networks and find open ports and security vulnerabilities"
LLM:    ["nmap", "vulnerability scan", "port discovery"]
Search: Find tools matching any of these terms
Result: nmap_scan, masscan, vulnerability_scanner
```

### Example 2: Technical Query
```
Input:  "api endpoint fuzzing security testing"
LLM:    ["api fuzzer", "security test", "endpoint test"]
Search: Find tools matching any of these terms
Result: api_fuzzer, http_fuzzer, endpoint_tester
```

### Example 3: Simple Query
```
Input:  "nmap"
LLM:    ["nmap", "network scanner", "port scanner"]
Search: Find tools matching any of these terms
Result: nmap_scan, nmap_advanced_scan, network_probe
```

## 🔧 Configuration

### LLM Settings

**Model**: `gpt-5` (configurable in database)
- Advanced query understanding
- Fast response time
- Excellent accuracy for keyword extraction

**Temperature**: `0.3`
- Low temperature for consistent results
- Reduces randomness
- Reliable keyword extraction

### Prompt Engineering

The system uses carefully crafted prompts:

1. **Extraction Rules**:
   - Extract 1-3 keywords
   - Focus on technical terms
   - Remove filler words
   - Prioritize tool names

2. **Examples**:
   - Multiple examples in system prompt
   - Show input → output transformations
   - Guide LLM behavior

3. **Format**:
   - Comma-separated list
   - Easy to parse
   - Consistent structure

## 🎛️ Advanced Features

### Query Expansion (Optional)

The QueryOptimizer also supports query expansion:

```python
keywords = ["nmap"]
expanded = await query_optimizer.expand_query(keywords)
# Result: ["nmap", "network scanner", "port scanner", "network mapping"]
```

This can be enabled for even better coverage.

### Custom Search Strategies

Developers can customize the search process:

```python
# Adjust keyword count
optimized = await query_optimizer.optimize_query(
    user_query,
    max_keywords=5  # Get more keywords
)

# Enable query expansion
expanded = await query_optimizer.expand_query(optimized)

# Use expanded keywords for search
results = await embedding_service.search_tools(expanded, limit=20)
```

## 📝 Logging and Monitoring

The system logs each optimization step:

```
INFO: Query optimization: 'I need to scan a network' → ['nmap', 'port scan']
INFO: Semantic search with 2 optimized keywords
INFO: Found 5 tools matching optimized query
```

This helps with:
- Debugging search issues
- Understanding user intent
- Improving prompts

## 🔮 Future Enhancements

Potential improvements:

1. **User Feedback Loop**
   - Learn from user selections
   - Improve keyword extraction
   - Personalize results

2. **Contextual Search**
   - Remember previous queries
   - Understand conversation context
   - Refine based on history

3. **Multi-Language Support**
   - Translate queries to English
   - Extract keywords from any language
   - Global tool discovery

4. **A/B Testing**
   - Test different prompts
   - Compare search strategies
   - Optimize for accuracy

## 🎯 Summary

The two-stage LLM search architecture provides:

✅ **Intelligent Query Processing** - LLM extracts intent from natural language
✅ **Better Results** - Semantic search with optimized keywords
✅ **User-Friendly** - No need to learn tool names or syntax
✅ **Transparent** - Shows optimization process
✅ **Robust** - Multiple fallback strategies
✅ **Advanced** - Uses gpt-5 for optimization

This architecture makes Meta-MCP a powerful tool discovery system that understands user intent and finds the right tools efficiently.
