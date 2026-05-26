"""Frontend presenters that convert domain models into template-friendly content."""

from __future__ import annotations

import ipaddress
import json
from datetime import UTC, datetime

from app.models.history import GeolocationResultModel, LookupHistoryRecordModel
from app.models.user import UserModel
from app.web.view_models import (
    AuthFeatureViewModel,
    AuthPageViewModel,
    DashboardPageViewModel,
    DetailItemViewModel,
    DetailSectionViewModel,
    HistoryRowViewModel,
    InsightCardViewModel,
    MetricCardViewModel,
    QuickActionViewModel,
    ResultPageViewModel,
)


def build_dashboard_page(
    *,
    current_user: UserModel,
    history: list[LookupHistoryRecordModel],
    history_limit: int,
    lookup_value: str,
    has_latest_result: bool,
) -> DashboardPageViewModel:
    """Prepare the dashboard view from recent history records."""

    history_rows = tuple(_build_history_row(record) for record in history)
    latest_record = history[0] if history else None
    distinct_countries = len({record.geolocation.country for record in history})

    metrics = (
        MetricCardViewModel(
            label="Saved signals",
            value=str(len(history)),
            caption=f"Up to {history_limit} archived lookup records are shown in the active desk window.",
        ),
        MetricCardViewModel(
            label="Latest timezone",
            value=latest_record.geolocation.timezone if latest_record else "Awaiting first trace",
            caption="Rendered directly from the normalized provider response.",
        ),
        MetricCardViewModel(
            label="Country spread",
            value=str(distinct_countries),
            caption="Distinct countries represented in the current archive slice.",
        ),
        MetricCardViewModel(
            label="Signed-in analyst",
            value=current_user.username,
            caption="Access to the desk is scoped to the authenticated account.",
        ),
    )

    insights = (
        InsightCardViewModel(
            title="Latest position",
            value=_build_location_label(latest_record.geolocation) if latest_record else "No archived signals yet",
            description="Most recent resolved location assembled from city, region, and country fields.",
        ),
        InsightCardViewModel(
            title="Archive stamp",
            value=_format_timestamp(latest_record.requested_at) if latest_record else "Waiting for first successful lookup",
            description="All timestamps are displayed in UTC for a consistent audit trail.",
        ),
        InsightCardViewModel(
            title="Carrier trace",
            value=latest_record.geolocation.isp if latest_record else "Provider data not recorded yet",
            description="Network metadata is stored together with every saved lookup snapshot.",
        ),
    )

    workflow_points = (
        "The lookup form validates and normalizes the IP before the result is archived.",
        "The dashboard keeps the latest session result and the persisted archive in one workflow.",
        "Stored records remain browsable without introducing a separate SPA state layer.",
    )

    lookup_examples = (
        QuickActionViewModel(
            label="Google DNS",
            value="8.8.8.8",
            description="Public IPv4 sample",
        ),
        QuickActionViewModel(
            label="Cloudflare Edge",
            value="1.1.1.1",
            description="Fast IPv4 sample",
        ),
        QuickActionViewModel(
            label="Google IPv6",
            value="2001:4860:4860::8888",
            description="Public IPv6 sample",
        ),
    )

    return DashboardPageViewModel(
        eyebrow="Protected lookup desk",
        title="Map live IP signals, archive each lookup, and reopen the trail without leaving the workspace.",
        description=(
            "Use the desk to validate an IPv4 or IPv6 address, store the normalized geolocation response, "
            "and reopen recent records from the same authenticated control surface."
        ),
        lookup_value=lookup_value,
        lookup_hint="Accepted formats: public IPv4 and IPv6 addresses. Leading and trailing spaces are trimmed first.",
        history_caption=(
            f"Displaying the latest {len(history)} archived snapshots."
            if history
            else "No archived snapshots are available yet."
        ),
        lookup_examples=lookup_examples,
        metrics=metrics,
        insights=insights,
        workflow_points=workflow_points,
        history_rows=history_rows,
        has_latest_result=has_latest_result,
    )


def build_auth_page(mode: str, *, username_value: str) -> AuthPageViewModel:
    """Prepare login or registration page content."""

    if mode == "register":
        return AuthPageViewModel(
            eyebrow="Provision access",
            title="Create a workspace account for the archived IP lookup flow.",
            description=(
                "Registration is intentionally compact: a validated username, a secure password, "
                "and immediate access to the protected lookup desk."
            ),
            form_action="/register",
            submit_label="Create account",
            submit_description="Usernames support letters, numbers, dots, hyphens, and underscores.",
            username_value=username_value,
            username_help="Use 3 to 50 characters with A-Z, a-z, 0-9, dot, underscore, or hyphen.",
            password_help="Choose 8 to 128 characters. A longer passphrase remains the safer option.",
            alternate_prompt="Already have access?",
            alternate_href="/login",
            alternate_label="Sign in instead",
            features=(
                AuthFeatureViewModel(
                    title="Shared validation layer",
                    description="The same validation rules support the API payloads and the web form.",
                ),
                AuthFeatureViewModel(
                    title="Cookie-backed session",
                    description="Successful authentication results in an HTTP-only cookie for protected routes.",
                ),
                AuthFeatureViewModel(
                    title="Direct handoff to work",
                    description="Create an account and move straight into the lookup desk without extra setup.",
                ),
            ),
        )

    return AuthPageViewModel(
        eyebrow="Resume session",
        title="Sign in to reopen the lookup desk and archived geolocation snapshots.",
        description=(
            "Use the same credentials handled by the API-backed authentication flow. "
            "The latest session result remains available while the cookie is valid."
        ),
        form_action="/login",
        submit_label="Sign in",
        submit_description="Authentication state is stored in a secure HTTP-only cookie.",
        username_value=username_value,
        username_help="Enter the username associated with your workspace account.",
        password_help="Passwords are verified with bcrypt before the token is issued.",
        alternate_prompt="Need a new account?",
        alternate_href="/register",
        alternate_label="Create one here",
        features=(
            AuthFeatureViewModel(
                title="Protected interface",
                description="Anonymous visitors are redirected until a valid cookie-backed session is present.",
            ),
            AuthFeatureViewModel(
                title="Session continuity",
                description="The desk restores the latest result without requiring a separate client-side store.",
            ),
            AuthFeatureViewModel(
                title="Unified backend boundaries",
                description="The web UI and the JSON API reuse the same services and repositories.",
            ),
        ),
    )


def build_result_page(
    *,
    geolocation: GeolocationResultModel,
    context_note: str,
    related_history: list[LookupHistoryRecordModel],
    back_href: str,
    back_label: str,
    primary_action_href: str | None = None,
    primary_action_label: str | None = None,
) -> ResultPageViewModel:
    """Prepare a detailed result page."""

    ip_version = _detect_ip_version(geolocation.ip_address)
    highlight_metrics = (
        MetricCardViewModel(
            label="Resolved position",
            value=_build_location_label(geolocation),
            caption="City, region, and country merged into a single readable label.",
        ),
        MetricCardViewModel(
            label="Coordinates",
            value=_format_coordinates(geolocation.latitude, geolocation.longitude),
            caption="Precise enough for a direct handoff to an external map.",
        ),
        MetricCardViewModel(
            label="Network trace",
            value=geolocation.isp,
            caption="Provider metadata is preserved across both result and archive views.",
        ),
    )

    detail_sections = (
        DetailSectionViewModel(
            title="Regional picture",
            description="Human-readable geographic fields returned by the upstream provider.",
            items=(
                DetailItemViewModel(label="Country", value=geolocation.country),
                DetailItemViewModel(label="Region", value=geolocation.region or "Not provided"),
                DetailItemViewModel(label="City", value=geolocation.city or "Not provided"),
                DetailItemViewModel(label="Timezone", value=geolocation.timezone),
            ),
        ),
        DetailSectionViewModel(
            title="Network signature",
            description="Technical identifiers retained from the normalized lookup response.",
            items=(
                DetailItemViewModel(label="IP address", value=geolocation.ip_address, monospace=True),
                DetailItemViewModel(label="IP version", value=ip_version),
                DetailItemViewModel(label="ISP / organization", value=geolocation.isp),
            ),
        ),
        DetailSectionViewModel(
            title="Coordinate handoff",
            description="Latitude and longitude are also prepared for a direct external map jump.",
            items=(
                DetailItemViewModel(label="Latitude", value=f"{geolocation.latitude:.6f}", monospace=True),
                DetailItemViewModel(label="Longitude", value=f"{geolocation.longitude:.6f}", monospace=True),
                DetailItemViewModel(
                    label="Map link",
                    value="Open coordinates in OpenStreetMap",
                    href=_build_map_url(geolocation.latitude, geolocation.longitude),
                ),
            ),
        ),
    )

    return ResultPageViewModel(
        eyebrow="Lookup snapshot",
        title=geolocation.ip_address,
        description="Detailed view of one normalized IP geolocation snapshot currently available in the workspace.",
        context_note=context_note,
        highlight_metrics=highlight_metrics,
        detail_sections=detail_sections,
        related_history=tuple(_build_history_row(record) for record in related_history),
        provider_payload_json=json.dumps(
            geolocation.provider_payload,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        ),
        back_href=back_href,
        back_label=back_label,
        primary_action_href=primary_action_href,
        primary_action_label=primary_action_label,
    )


def _build_history_row(record: LookupHistoryRecordModel) -> HistoryRowViewModel:
    """Convert a history record into a flat table row model."""

    return HistoryRowViewModel(
        id=record.id,
        ip_address=record.ip_address,
        location=_build_location_label(record.geolocation),
        timezone=record.geolocation.timezone,
        isp=record.geolocation.isp,
        coordinates=_format_coordinates(
            record.geolocation.latitude,
            record.geolocation.longitude,
        ),
        requested_at_label=_format_timestamp(record.requested_at),
        requested_at_iso=record.requested_at.astimezone(UTC).isoformat(),
    )


def _build_location_label(geolocation: GeolocationResultModel) -> str:
    """Build a compact location label from geolocation fields."""

    parts = [geolocation.city, geolocation.region, geolocation.country]
    return " • ".join(part for part in parts if part) or "Location unavailable"


def _format_timestamp(value: datetime) -> str:
    """Format timestamps in an explicit UTC representation."""

    return value.astimezone(UTC).strftime("%d %b %Y, %H:%M UTC")


def _format_coordinates(latitude: float, longitude: float) -> str:
    """Format coordinates for compact display."""

    return f"{latitude:.4f}, {longitude:.4f}"


def _build_map_url(latitude: float, longitude: float) -> str:
    """Build an OpenStreetMap link for the current coordinates."""

    return (
        "https://www.openstreetmap.org/"
        f"?mlat={latitude:.6f}&mlon={longitude:.6f}#map=8/{latitude:.6f}/{longitude:.6f}"
    )


def _detect_ip_version(ip_address: str) -> str:
    """Detect the IP version for display purposes."""

    try:
        return f"IPv{ipaddress.ip_address(ip_address).version}"
    except ValueError:
        return "Unknown"
