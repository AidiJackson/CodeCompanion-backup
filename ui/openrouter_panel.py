"""
OpenRouter Model Selection Panel for Streamlit UI
"""

import streamlit as st
from services.openrouter_models import (
    OPENROUTER_MODELS,
    TaskType,
    ModelTier,
    get_best_model
)
from services.model_browser import (
    get_model_catalog,
    get_recommended_models,
    get_model_summary,
    get_task_guide
)


def render_openrouter_panel():
    """Render OpenRouter model selection and info panel"""
    
    st.sidebar.markdown("---")
    st.sidebar.subheader("🚀 OpenRouter Models")
    
    # Check if OpenRouter is enabled
    from settings import settings
    
    if not settings.OPENROUTER_API_KEY:
        st.sidebar.warning("⚠️ OpenRouter API key not configured")
        st.sidebar.info("Add OPENROUTER_API_KEY to Secrets to enable 50+ premium models")
        return
    
    st.sidebar.success("✅ OpenRouter Enabled")
    
    # Model selection mode
    mode = st.sidebar.radio(
        "Selection Mode",
        ["Auto-Select (Recommended)", "Manual Selection"],
        help="Auto-select chooses the best model for each task type"
    )
    
    if mode == "Auto-Select (Recommended)":
        # Task type selection
        task = st.sidebar.selectbox(
            "Task Type",
            options=[t.value for t in TaskType],
            index=0,
            help="System will automatically choose the best model"
        )
        
        # Show recommended model
        best = get_best_model(task)
        recommendations = get_recommended_models(task)
        
        if recommendations:
            st.sidebar.info(f"**Selected:** {recommendations[0]['name']}")
            
            with st.sidebar.expander("📋 Top Models for This Task"):
                for rec in recommendations[:3]:
                    st.markdown(f"**{rec['name']}**")
                    st.caption(rec['description'])
        
        # Store selection in session state
        st.session_state.selected_model = None  # Auto mode
        st.session_state.task_type = task
    
    else:
        # Manual model selection
        catalog = get_model_catalog()
        
        # Tier selection
        tier = st.sidebar.selectbox(
            "Model Tier",
            options=list(catalog.keys()),
            format_func=lambda x: x.upper()
        )
        
        # Model selection within tier
        models = catalog[tier]
        model_options = {m['id']: f"{m['name']} - {m['description'][:50]}..." for m in models}
        
        selected = st.sidebar.selectbox(
            "Choose Model",
            options=list(model_options.keys()),
            format_func=lambda x: model_options[x]
        )
        
        # Show model details
        selected_model = next(m for m in models if m['id'] == selected)
        with st.sidebar.expander("ℹ️ Model Details"):
            st.markdown(f"**{selected_model['name']}**")
            st.caption(selected_model['description'])
            st.caption(f"Context: {selected_model['context']}")
            st.caption(f"Strengths: {selected_model['strengths']}")
        
        # Store selection in session state
        st.session_state.selected_model = selected
        st.session_state.task_type = 'general'
    
    # Model guide
    with st.sidebar.expander("📚 Model Selection Guide"):
        guide = get_task_guide()
        for task, recommendation in guide.items():
            st.caption(recommendation)


def get_current_model_config():
    """Get current model configuration from session state"""
    if not hasattr(st.session_state, 'selected_model'):
        return None, 'general'
    
    return (
        st.session_state.get('selected_model'),
        st.session_state.get('task_type', 'general')
    )
