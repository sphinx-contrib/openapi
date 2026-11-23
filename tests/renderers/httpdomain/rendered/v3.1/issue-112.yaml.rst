.. http:get:: /users

   **Get all users.**

   :queryparam role:
   :resjsonarr id:
      .. openapi-commonmark:: "The user ID."

   :resjsonarrtype id: integer
   :resjsonarr username:
      .. openapi-commonmark:: "The user name."

   :resjsonarrtype username: string
   :resjsonarr deleted:
      .. openapi-commonmark:: "Whether the user account has been deleted."

   :resjsonarrtype deleted: boolean

   :statuscode 200:
      .. openapi-commonmark:: "A list of all users."



.. http:get:: /users/{userID}

   **Get a user by ID.**

   :param userID:
   :paramtype userID: string
   :resjson id:
      .. openapi-commonmark:: "The user ID."

   :resjsonobj id: integer
   :resjson username:
      .. openapi-commonmark:: "The user name."

   :resjsonobj username: string
   :resjson bio:
      .. openapi-commonmark:: "A brief bio about the user."

   :resjsonobj bio: string, null
   :resjson deleted:
      .. openapi-commonmark:: "Whether the user account has been deleted."

   :resjsonobj deleted: boolean
   :resjson created_at:
      .. openapi-commonmark:: "The date the user account was created."

   :resjsonobj created_at: string:date
   :resjson deleted_at:
      .. openapi-commonmark:: "The date the user account was deleted."

   :resjsonobj deleted_at: string:date

   :statuscode 200:
      .. openapi-commonmark:: "The expected information about a user."
