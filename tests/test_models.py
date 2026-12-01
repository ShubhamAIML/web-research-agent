import pytest
from pydantic import ValidationError
from app.models import ResearchRequest

def test_valid_request():
    request = ResearchRequest(topic="AI industry in India", depth="standard")
    assert request.depth == "standard"

def test_topic_is_trimmed():
    request = ResearchRequest(topic="  AI industry in India  ")
    assert request.topic == "AI industry in India"

def test_blank_topic_rejected():
    with pytest.raises(ValidationError):
        ResearchRequest(topic="     ")

def test_invalid_depth_rejected():
    with pytest.raises(ValidationError):
        ResearchRequest(topic="AI industry in India", depth="extreme")


def test_search_quality_filters():
    req = ResearchRequest(
        topic="AI market trends",
        depth="deep",
        time_range="month",
        include_domains=["https://arxiv.org/list", "reuters.com", "invalid"],
        exclude_domains=["pinterest.com/ideas"],
    )
    assert req.time_range == "month"
    assert req.include_domains == ["arxiv.org", "reuters.com"]
    assert req.exclude_domains == ["pinterest.com"]


def test_any_time_range_normalizes_to_none():
    req = ResearchRequest(topic="AI market trends", time_range="any")
    assert req.time_range is None


def test_invalid_time_range_rejected():
    with pytest.raises(ValidationError):
        ResearchRequest(topic="AI market trends", time_range="decade")
