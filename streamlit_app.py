# Streamlit Interface for Dynamic Knowledge Base
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
import time
import threading
from pathlib import Path

# Import our system components
try:
    from main_dynamic_kb import DynamicKnowledgeBase
    from config import config
    SYSTEM_AVAILABLE = True
except ImportError as e:
    st.error(f"Could not import system components: {e}")
    SYSTEM_AVAILABLE = False

# Streamlit page config
st.set_page_config(
    page_title="Dynamic Knowledge Base",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'kb_system' not in st.session_state:
    st.session_state.kb_system = None
    st.session_state.initialized = False
    st.session_state.last_update = None
    st.session_state.update_history = []

def initialize_system():
    """Initialize the knowledge base system"""
    if not SYSTEM_AVAILABLE:
        return False
        
    try:
        if st.session_state.kb_system is None:
            with st.spinner("Initializing Dynamic Knowledge Base..."):
                st.session_state.kb_system = DynamicKnowledgeBase()
                success = st.session_state.kb_system.initialize_system()
                st.session_state.initialized = success
                return success
        return st.session_state.initialized
    except Exception as e:
        st.error(f"Failed to initialize system: {e}")
        return False

def main():
    """Main Streamlit application"""
    
    # Title and header
    st.title("🧠 Dynamic Knowledge Base Expansion")
    st.markdown("---")
    
    if not SYSTEM_AVAILABLE:
        st.error("System components not available. Please check your installation.")
        st.markdown("""
        ### Installation Required
        
        Please install the required dependencies:
        ```bash
        pip install -r requirements.txt
        ```
        """)
        return
    
    # Initialize system
    if not st.session_state.initialized:
        if st.button("🚀 Initialize System", type="primary"):
            if initialize_system():
                st.success("✅ System initialized successfully!")
                st.rerun()
            else:
                st.error("❌ Failed to initialize system")
                return
    
    if not st.session_state.initialized:
        st.info("👆 Please initialize the system first")
        return
    
    # Sidebar
    with st.sidebar:
        st.header("🛠️ System Controls")
        
        # Manual refresh button
        if st.button("🔄 Refresh Knowledge Base", type="primary"):
            with st.spinner("Updating knowledge base..."):
                result = st.session_state.kb_system.refresh_knowledge_base()
                st.session_state.last_update = datetime.now()
                st.session_state.update_history.append({
                    'timestamp': st.session_state.last_update.isoformat(),
                    'result': result
                })
                st.success("✅ Knowledge base updated!")
                st.rerun()
        
        # System stats
        st.subheader("📊 System Status")
        if st.session_state.last_update:
            st.metric("Last Update", st.session_state.last_update.strftime("%H:%M:%S"))
        
        # Export button
        if st.button("📤 Export Knowledge Base"):
            with st.spinner("Exporting..."):
                export_path = st.session_state.kb_system.export_knowledge_base()
                if export_path:
                    st.success(f"✅ Exported to: {Path(export_path).name}")
                else:
                    st.error("❌ Export failed")
        
        st.markdown("---")
        
        # Configuration
        st.subheader("⚙️ Configuration")
        st.info(f"**Update Interval:** {config.UPDATE_INTERVAL_MINUTES} minutes")
        st.info(f"**Chunk Size:** {config.CHUNK_SIZE}")
        st.info(f"**Embedding Model:** {config.EMBEDDING_MODEL}")
    
    # Main content area
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🤖 Chatbot", "🔍 Search", "📊 Analytics", "📝 Add Content", "⚙️ System Info"])

    with tab1:
        chatbot_interface()

    with tab2:
        search_interface()

    with tab3:
        analytics_interface()

    with tab4:
        add_content_interface()

    with tab5:
        system_info_interface()
def chatbot_interface():
    """Conversational chatbot interface using the knowledge base"""
    st.header("🤖 Chatbot - Ask Anything!")
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []

    user_input = st.text_input("Ask a question:", key="chatbot_input", placeholder="Ask about any document, topic, or PDF...")
    if st.button("💬 Ask", key="chatbot_ask") and user_input:
        with st.spinner("Searching knowledge base..."):
            try:
                results = st.session_state.kb_system.search_knowledge_base(user_input, n_results=1)
                if results and len(results) > 0:
                    answer = results[0].get('document', '') or results[0].get('content', '')
                    source = results[0].get('metadata', {}).get('source', 'Unknown')
                    st.session_state.chat_history.append({
                        'question': user_input,
                        'answer': answer,
                        'source': source
                    })
                else:
                    st.session_state.chat_history.append({
                        'question': user_input,
                        'answer': "Sorry, I couldn't find an answer in the knowledge base.",
                        'source': None
                    })
            except Exception as e:
                st.session_state.chat_history.append({
                    'question': user_input,
                    'answer': f"Error: {e}",
                    'source': None
                })

    # Display chat history
    for entry in reversed(st.session_state.chat_history):
        st.markdown(f"**You:** {entry['question']}")
        st.markdown(f"**Bot:** {entry['answer']}")
        if entry['source']:
            st.caption(f"Source: {entry['source']}")
        st.markdown("---")

def search_interface():
    """Search interface tab"""
    st.header("🔍 Search Knowledge Base")
    
    # Search input
    query = st.text_input("Enter your search query:", placeholder="What would you like to know?")
    
    col1, col2 = st.columns([1, 4])
    with col1:
        num_results = st.selectbox("Number of results:", [3, 5, 10, 20], index=1)
    
    if st.button("🔍 Search", type="primary") and query:
        with st.spinner("Searching..."):
            try:
                results = st.session_state.kb_system.search_knowledge_base(query, num_results)
                
                if results:
                    st.success(f"Found {len(results)} results")
                    
                    for i, result in enumerate(results, 1):
                        with st.expander(f"Result {i} - Similarity: {result['similarity_score']:.3f}"):
                            st.write("**Content:**")
                            st.write(result['content'])
                            
                            st.write("**Metadata:**")
                            metadata_df = pd.DataFrame([result['metadata']]).T
                            metadata_df.columns = ['Value']
                            st.dataframe(metadata_df)
                else:
                    st.warning("No results found for your query")
                    
            except Exception as e:
                st.error(f"Search failed: {e}")

def analytics_interface():
    """Analytics and statistics interface"""
    def is_flat_dict(d):
        return all(not isinstance(v, (dict, list)) for v in d.values())

    def to_str(val):
        if isinstance(val, dict):
            return {k: to_str(v) for k, v in val.items()}
        elif isinstance(val, list):
            return [to_str(v) for v in val]
        else:
            return str(val)

    try:
        stats = st.session_state.kb_system.get_system_stats()
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        total_docs = stats.get('vector_database', {}).get('total_documents', 0)
        with col1:
            st.metric("Total Documents", total_docs)
        with col2:
            st.metric("Unique Sources", stats.get('vector_database', {}).get('unique_sources', 0))
        with col3:
            st.metric("Total Updates", stats.get('processing_stats', {}).get('total_updates', 0))
        with col4:
            st.metric("Processed Files", stats.get('document_processing', {}).get('total_processed_files', 0))

        # User feedback if no documents
        if total_docs == 0:
            st.warning("No documents found in the knowledge base. Try using 'Force Re-index All Documents' in the sidebar and ensure your files are in the correct folder.")

        # Charts
        col1, col2 = st.columns(2)
        with col1:
            # File types distribution
            file_types = stats.get('vector_database', {}).get('file_types', [])
            if file_types:
                import plotly.express as px
                fig = px.pie(
                    values=[1] * len(file_types),
                    names=file_types,
                    title="Document Types Distribution"
                )
                st.plotly_chart(fig, use_container_width=True)
        with col2:
            # Update history
            if st.session_state.update_history:
                update_times = [datetime.fromisoformat(u['timestamp']) for u in st.session_state.update_history]
                update_counts = [u['result'].get('new_documents', 0) +
                               u['result'].get('web_content', 0) +
                               u['result'].get('rss_articles', 0) for u in st.session_state.update_history]
                import plotly.express as px
                fig = px.line(
                    x=update_times,
                    y=update_counts,
                    title="Documents Added Over Time",
                    labels={'x': 'Time', 'y': 'Documents Added'}
                )
                st.plotly_chart(fig, use_container_width=True)
        # Detailed stats
        st.subheader("📋 Detailed Statistics")
        # Vector database stats
        with st.expander("🗄️ Vector Database"):
            if stats.get('vector_database'):
                import pandas as pd
                vd = stats['vector_database']
                if isinstance(vd, dict) and is_flat_dict(vd):
                    safe_vd = {k: str(v) for k, v in vd.items()}
                    st.dataframe(pd.DataFrame([safe_vd]))
                else:
                    st.json(to_str(vd))
        # Document processing stats
        with st.expander("📄 Document Processing"):
            if stats.get('document_processing'):
                import pandas as pd
                dp = stats['document_processing']
                if isinstance(dp, dict) and is_flat_dict(dp):
                    safe_dp = {k: str(v) for k, v in dp.items()}
                    st.dataframe(pd.DataFrame([safe_dp]))
                else:
                    st.json(to_str(dp))
        # Web scraping stats
        with st.expander("🌐 Web Scraping"):
            if stats.get('web_scraping'):
                import pandas as pd
                ws = stats['web_scraping']
                if isinstance(ws, dict) and is_flat_dict(ws):
                    safe_ws = {k: str(v) for k, v in ws.items()}
                    st.dataframe(pd.DataFrame([safe_ws]))
                else:
                    st.json(to_str(ws))
    except Exception as e:
        st.error(f"Failed to load analytics: {e}")

def add_content_interface():
    """Add content interface"""
    st.header("📝 Add Content to Knowledge Base")
    
    tab1, tab2, tab3 = st.tabs(["📝 Text Input", "🌐 URL", "📁 File Upload"])
    
    with tab1:
        st.subheader("Add Text Content")
        
        text_input = st.text_area(
            "Enter text content:",
            height=200,
            placeholder="Paste your text content here..."
        )
        
        source_name = st.text_input(
            "Source name (optional):",
            placeholder="e.g., manual_input, research_notes"
        )
        
        if st.button("➕ Add Text Content", type="primary") and text_input:
            with st.spinner("Adding content..."):
                try:
                    source = source_name or "manual_text_input"
                    success = st.session_state.kb_system.add_document_from_text(text_input, source)
                    
                    if success:
                        st.success("✅ Text content added successfully!")
                    else:
                        st.error("❌ Failed to add text content")
                        
                except Exception as e:
                    st.error(f"Error adding text content: {e}")
    
    with tab2:
        st.subheader("Add Content from URL")
        
        url_input = st.text_input(
            "Enter URL:",
            placeholder="https://example.com/article"
        )
        
        if st.button("🌐 Add from URL", type="primary") and url_input:
            with st.spinner("Scraping URL..."):
                try:
                    success = st.session_state.kb_system.add_document_from_url(url_input)
                    
                    if success:
                        st.success("✅ URL content added successfully!")
                    else:
                        st.error("❌ Failed to add URL content")
                        
                except Exception as e:
                    st.error(f"Error adding URL content: {e}")
    
    with tab3:
        st.subheader("Upload Files")
        st.info("💡 Tip: Place files in the `data/documents/` folder for automatic processing during updates")
        
        supported_types = config.SUPPORTED_EXTENSIONS
        st.write(f"**Supported file types:** {', '.join(supported_types)}")
        
        # Show data directory path
        data_dir = config.DATA_DIR / 'documents'
        st.code(f"Data directory: {data_dir}")
        
        if st.button("📁 Process Files in Data Directory"):
            with st.spinner("Processing files..."):
                try:
                    result = st.session_state.kb_system._process_new_local_files()
                    if result:
                        st.success(f"✅ Processed {len(result)} documents from data directory")
                    else:
                        st.info("ℹ️ No new files found to process")
                except Exception as e:
                    st.error(f"Error processing files: {e}")

def system_info_interface():
    """System information interface"""
    st.header("⚙️ System Information")
    
    try:
        stats = st.session_state.kb_system.get_system_stats()
        
        # Environment info
        st.subheader("🖥️ Environment")
        col1, col2 = st.columns(2)
        
        with col1:
            st.info(f"**Environment:** {stats.get('system', {}).get('environment', 'Unknown')}")
            st.info(f"**Base Directory:** {stats.get('system', {}).get('base_directory', 'Unknown')}")
        
        with col2:
            st.info(f"**Last Update:** {stats.get('system', {}).get('last_update', 'Never')}")
            st.info(f"**Total Updates:** {stats.get('system', {}).get('total_updates', 0)}")
        
        # Configuration
        st.subheader("⚙️ Configuration")
        config_data = {
            "Embedding Model": config.EMBEDDING_MODEL,
            "Chunk Size": config.CHUNK_SIZE,
            "Chunk Overlap": config.CHUNK_OVERLAP,
            "Update Interval (minutes)": config.UPDATE_INTERVAL_MINUTES,
            "Max Documents per Update": config.MAX_DOCUMENTS_PER_UPDATE,
            "Similarity Threshold": config.SIMILARITY_THRESHOLD,
            "Max Search Results": config.MAX_SEARCH_RESULTS,
            "Automatic Updates Enabled": config.ENABLE_AUTOMATIC_UPDATES,
            "Web Scraping Enabled": config.WEB_SCRAPING_ENABLED,
            "Backup Enabled": config.ENABLE_BACKUP,
        }
        
        # Ensure all values are strings to avoid ArrowTypeError
        config_df = pd.DataFrame(
            [(k, str(v)) for k, v in config_data.items()],
            columns=['Setting', 'Value']
        )
        st.dataframe(config_df, use_container_width=True)
        
        # Data sources
        st.subheader("📡 Data Sources")
        data_sources = config.get_data_sources()
        
        for source_type, source_config in data_sources.items():
            with st.expander(f"{source_type.replace('_', ' ').title()}"):
                st.json(source_config)
        
        # Recent activity
        st.subheader("📋 Recent Activity")
        if st.session_state.update_history:
            recent_updates = st.session_state.update_history[-5:]  # Last 5 updates
            for update in reversed(recent_updates):
                timestamp = datetime.fromisoformat(update['timestamp']).strftime("%Y-%m-%d %H:%M:%S")
                result = update['result']
                
                with st.expander(f"Update: {timestamp}"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("New Documents", result.get('new_documents', 0))
                    with col2:
                        st.metric("Web Content", result.get('web_content', 0))
                    with col3:
                        st.metric("RSS Articles", result.get('rss_articles', 0))
                    
                    if result.get('errors'):
                        st.error("Errors occurred:")
                        for error in result['errors']:
                            st.write(f"• {error}")
        else:
            st.info("No recent updates to display")
            
    except Exception as e:
        st.error(f"Failed to load system information: {e}")

# Auto-refresh functionality
def auto_refresh():
    """Auto refresh the interface periodically"""
    if st.session_state.get('auto_refresh', False):
        time.sleep(30)  # Refresh every 30 seconds
        st.rerun()

if __name__ == "__main__":
    main()