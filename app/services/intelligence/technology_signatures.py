"""
Technology detection signatures.
"""

from app.services.intelligence.enums import TechnologyCategory

TECH_SIGNATURES = {
    "React": {
        "category": TechnologyCategory.FRONTEND,
        "signatures": [
            "__REACT_DEVTOOLS_GLOBAL_HOOK__",
            "react.production.min.js",
            "react-dom",
            "_reactRootContainer",
            "data-reactroot",
        ],
    },
    "Next.js": {
        "category": TechnologyCategory.FRONTEND,
        "signatures": [
            "__NEXT_DATA__",
            "/_next/",
            "_next/static",
            "next.config",
        ],
    },
    "Vue": {
        "category": TechnologyCategory.FRONTEND,
        "signatures": [
            "__VUE__",
            "vue.js",
            "vue.runtime",
            "data-v-",
        ],
    },
    "Angular": {
        "category": TechnologyCategory.FRONTEND,
        "signatures": [
            "ng-version",
            "angular.js",
            "main.ts",
            "zone.js",
        ],
    },
    "Tailwind CSS": {
        "category": TechnologyCategory.FRONTEND,
        "signatures": [
            "tailwindcss",
            "tw-",
            "--tw-",
        ],
    },
    "Bootstrap": {
        "category": TechnologyCategory.FRONTEND,
        "signatures": [
            "bootstrap.min.css",
            "bootstrap.bundle",
            "btn-primary",
        ],
    },
    "FastAPI": {
        "category": TechnologyCategory.BACKEND,
        "signatures": [
            "fastapi",
            "swagger-ui",
            "/openapi.json",
            "/docs",
        ],
    },
    "Django": {
        "category": TechnologyCategory.BACKEND,
        "signatures": [
            "csrftoken",
            "__admin__",
            "django",
        ],
    },
    "Laravel": {
        "category": TechnologyCategory.BACKEND,
        "signatures": [
            "laravel_session",
            "csrf-token",
        ],
    },
    "Cloudflare": {
        "category": TechnologyCategory.CDN,
        "signatures": [
            "__cf_bm",
            "cloudflare",
            "cf-cache-status",
        ],
    },
    "Stripe": {
        "category": TechnologyCategory.PAYMENT,
        "signatures": [
            "js.stripe.com",
            "stripe.js",
            "stripe",
        ],
    },
    "Firebase": {
        "category": TechnologyCategory.CLOUD,
        "signatures": [
            "firebase",
            "gstatic",
            "firebaseapp",
        ],
    },
    "Supabase": {
        "category": TechnologyCategory.DATABASE,
        "signatures": [
            "supabase",
            "supabase.co",
        ],
    },
}
