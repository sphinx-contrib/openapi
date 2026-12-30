.. http:get:: /pets

   .. openapi-commonmark:: "Returns all pets from the system that the user has access to\n"


   :queryparam tags:
      .. openapi-commonmark:: "tags to filter by"

   :queryparamtype tags: array
   :queryparam limit:
      .. openapi-commonmark:: "maximum number of results to return"

   :queryparamtype limit: integer:int32
   :resjsonarr name:
   :resjsonarrtype name: string, required
   :resjsonarr tag:
   :resjsonarrtype tag: string
   :resjsonarr id:
   :resjsonarrtype id: integer:int64, required

   :statuscode 200:
      .. openapi-commonmark:: "pet response"


   :response default:
      .. openapi-commonmark:: "unexpected error"


.. http:post:: /pets

   .. openapi-commonmark:: "Creates a new pet in the store.  Duplicates are allowed"


   :reqjson name:
   :reqjsonobj name: string, required
   :reqjson tag:
   :reqjsonobj tag: string


   :resjson name:
   :resjsonobj name: string, required
   :resjson tag:
   :resjsonobj tag: string
   :resjson id:
   :resjsonobj id: integer:int64, required

   :statuscode 200:
      .. openapi-commonmark:: "pet response"


   :response default:
      .. openapi-commonmark:: "unexpected error"


.. http:get:: /pets/{id}

   .. openapi-commonmark:: "Returns a user based on a single ID, if the user does not have access to the pet"


   :param id:
      .. openapi-commonmark:: "ID of pet to fetch"

   :paramtype id: integer:int64, required
   :resjson name:
   :resjsonobj name: string, required
   :resjson tag:
   :resjsonobj tag: string
   :resjson id:
   :resjsonobj id: integer:int64, required

   :statuscode 200:
      .. openapi-commonmark:: "pet response"


   :response default:
      .. openapi-commonmark:: "unexpected error"


.. http:delete:: /pets/{id}

   .. openapi-commonmark:: "deletes a single pet based on the ID supplied"


   :param id:
      .. openapi-commonmark:: "ID of pet to delete"

   :paramtype id: integer:int64, required
   :statuscode 204:
      .. openapi-commonmark:: "pet deleted"

   :response default:
      .. openapi-commonmark:: "unexpected error"
