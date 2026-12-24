import os
from unittest import TestCase
from unittest.mock import Mock, patch

from backend import providers
from backend.catalog import ROLES


class Hosted(TestCase):
    @patch.dict(os.environ, {"VECTOR_MODE": "precomputed"})
    def test_role_search(self):
        row = Mock(metadata={"text": "Introduction", "source": "Guide"})
        with (
            patch.object(providers, "hosted_index") as index,
            patch.object(
                providers,
                "role_vectors",
                return_value={name: [1] * 768 for name in ROLES},
            ),
            patch.object(providers, "vector_client") as local,
        ):
            index.return_value.query.return_value.matches = [row]
            for role in list(ROLES) + ["Backend Software Engineer"]:
                self.assertEqual(
                    providers.retrieve(role + " skills learning roadmap")[0]["source"],
                    "Guide",
                )
            self.assertEqual(
                providers.retrieve("Photographer skills learning roadmap"), []
            )
            self.assertEqual(
                len(index.return_value.query.call_args.kwargs["vector"]), 768
            )
            local.assert_not_called()
